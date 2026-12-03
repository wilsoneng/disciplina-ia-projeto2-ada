"""Exporta e congela o dataset v1 da Cardano (ADAUSDT) a partir do fazza_intelligence.db.

Somente leitura no banco SQLite: nao modifica nenhum arquivo do sistema de trade.
Gera:
  - data/ada_snapshots_v1.csv   (base tabular limpa e congelada na data de corte)
  - dicionario_dados.md         (descricao, tipo e unidade de cada coluna)
"""

import json
import os
import sqlite3
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "..", "..", "fazza_intelligence.db"))
DATA_DIR = os.path.join(BASE_DIR, "data")
CSV_OUT = os.path.join(DATA_DIR, "ada_snapshots_v1.csv")
DICT_OUT = os.path.join(BASE_DIR, "dicionario_dados.md")

# Data de corte fixa para reprodutibilidade (v1)
CUTOFF_UTC = "2026-12-03 01:40:13"
HORIZON_HOURS = 2
TOLERANCE_MIN = 10
THRESHOLD_PCT = 0.5


def parse_json_field(series, key):
    def _extract(val):
        if pd.isna(val) or not isinstance(val, str):
            return np.nan
        try:
            obj = json.loads(val)
            return obj.get(key, np.nan)
        except Exception:
            return np.nan

    return series.apply(_extract)


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"Banco nao encontrado em: {DB_PATH}")

    # Abertura estritamente em modo somente leitura (URI ro)
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    query = """
        SELECT *
        FROM historico_temporal
        WHERE ativo = 'ADAUSDT'
          AND timestamp <= ?
        ORDER BY timestamp ASC
    """
    df = pd.read_sql_query(query, conn, params=(CUTOFF_UTC,))
    conn.close()

    print(f"Registros brutos lidos (ate {CUTOFF_UTC}): {len(df)} linhas x {df.shape[1]} colunas")

    # 1. Remover blob raw_json (duplica as colunas e inviabiliza CSV enxuto)
    if "raw_json" in df.columns:
        df = df.drop(columns=["raw_json"])

    # 2. Descompactar colunas JSON em atributos tabulares limpos
    df["bsl_price"] = pd.to_numeric(parse_json_field(df["maior_bsl"], "preco"), errors="coerce")
    df["bsl_dist_pct"] = pd.to_numeric(parse_json_field(df["maior_bsl"], "dist_pct"), errors="coerce")
    df["bsl_usd_est"] = pd.to_numeric(parse_json_field(df["maior_bsl"], "usd_est"), errors="coerce")

    df["ssl_price"] = pd.to_numeric(parse_json_field(df["maior_ssl"], "preco"), errors="coerce")
    df["ssl_dist_pct"] = pd.to_numeric(parse_json_field(df["maior_ssl"], "dist_pct"), errors="coerce")
    df["ssl_usd_est"] = pd.to_numeric(parse_json_field(df["maior_ssl"], "usd_est"), errors="coerce")

    df["asian_raid_price"] = pd.to_numeric(parse_json_field(df["asian_raid_target"], "price"), errors="coerce")
    df["asian_raid_type"] = parse_json_field(df["asian_raid_target"], "type")

    df = df.drop(columns=["maior_bsl", "maior_ssl", "asian_raid_target"])

    # 3. Adicionar defasagens estritamente passadas (t - 30 min, tolerancia +/-10 min)
    #    para permitir atributos de variacao de curto prazo sem vazamento futuro
    ts = pd.to_datetime(df["timestamp"])
    df["_ts"] = ts
    ref_past = df[["_ts", "rsi_1h", "cvd_buy_pct", "close_1h"]].copy()
    ref_past = ref_past.rename(
        columns={
            "_ts": "_ts_past",
            "rsi_1h": "rsi_1h_lag30m",
            "cvd_buy_pct": "cvd_buy_pct_lag30m",
            "close_1h": "close_1h_lag30m",
        }
    )
    df["_ts_target_past"] = df["_ts"] - pd.Timedelta(minutes=30)
    merged_past = pd.merge_asof(
        df.sort_values("_ts_target_past"),
        ref_past.sort_values("_ts_past"),
        left_on="_ts_target_past",
        right_on="_ts_past",
        direction="nearest",
        tolerance=pd.Timedelta(minutes=TOLERANCE_MIN),
    ).sort_values("_ts").reset_index(drop=True)

    # 4. Calcular variavel alvo: retorno de close_1h exatamente em t + 2h (tolerancia +/-10 min)
    ref_fut = merged_past[["_ts", "close_1h"]].copy().rename(
        columns={"_ts": "_ts_fut", "close_1h": "_close_fut_2h"}
    )
    merged_past["_ts_target_fut"] = merged_past["_ts"] + pd.Timedelta(hours=HORIZON_HOURS)
    merged_full = pd.merge_asof(
        merged_past.sort_values("_ts_target_fut"),
        ref_fut.sort_values("_ts_fut"),
        left_on="_ts_target_fut",
        right_on="_ts_fut",
        direction="nearest",
        tolerance=pd.Timedelta(minutes=TOLERANCE_MIN),
    ).sort_values("_ts").reset_index(drop=True)

    ret_pct = (merged_full["_close_fut_2h"] / merged_full["close_1h"] - 1.0) * 100.0
    target = pd.Series(pd.NA, index=merged_full.index, dtype="object")
    mask_valid = ret_pct.notna()
    target.loc[mask_valid] = "Neutro"
    target.loc[mask_valid & (ret_pct > THRESHOLD_PCT)] = "Alta"
    target.loc[mask_valid & (ret_pct < -THRESHOLD_PCT)] = "Baixa"
    merged_full["target_2h"] = target

    # Remover colunas auxiliares (sem incluir retorno futuro continuo para evitar vazamento)
    aux_cols = ["_ts", "_ts_past", "_ts_target_past", "_ts_fut", "_ts_target_fut", "_close_fut_2h"]
    df_final = merged_full.drop(columns=aux_cols)

    # Remover linhas sem alvo definido (lacunas de coleta ou ultimas 2 horas do periodo)
    n_antes = len(df_final)
    df_final = df_final[df_final["target_2h"].notna() & (df_final["target_2h"] != "nan")].reset_index(drop=True)
    n_removidas = n_antes - len(df_final)

    df_final.to_csv(CSV_OUT, index=False)

    print(f"Linhas removidas por ausencia de snapshot em t+{HORIZON_HOURS}h: {n_removidas}")
    print(f"Dataset final salvo: {CSV_OUT} -> {df_final.shape[0]} linhas x {df_final.shape[1]} colunas")
    print("Distribuicao do alvo (target_2h):")
    vc = df_final["target_2h"].value_counts()
    for k, v in vc.items():
        print(f"  {k:8s}: {v:4d} ({v / len(df_final) * 100:.2f}%)")

    # 5. Gerar dicionario de dados
    descricoes = {
        "id": ("Identificador sequencial do snapshot no banco original (descartar no modelo)", "adimensional"),
        "timestamp": ("Data e hora UTC da coleta do snapshot (intervalo nominal de 30 min)", "ISO-8601 UTC"),
        "ativo": ("Simbolo do par negociado (constante: ADAUSDT)", "texto"),
        "mfi": ("Money Flow Index (14 periodos, 1h)", "0 a 100"),
        "adx": ("Average Directional Index (forca da tendencia, 1h)", "0 a 100"),
        "plus_di": ("Indicador direcional positivo (+DI, 1h)", "0 a 100"),
        "minus_di": ("Indicador direcional negativo (-DI, 1h)", "0 a 100"),
        "rsi_1h": ("Relative Strength Index no grafico de 1 hora (Binance)", "0 a 100"),
        "rsi_4h": ("Relative Strength Index no grafico de 4 horas (Binance)", "0 a 100"),
        "rsi_bingx_1h": ("Relative Strength Index no grafico de 1 hora (BingX)", "0 a 100"),
        "vwap": ("Volume Weighted Average Price (Binance)", "USDT"),
        "vwap_bingx": ("Volume Weighted Average Price (BingX)", "USDT"),
        "ema9_1h": ("Media Movel Exponencial de 9 periodos (1h)", "USDT"),
        "sma21_1h": ("Media Movel Simples de 21 periodos (1h)", "USDT"),
        "ema200_1h": ("Media Movel Exponencial de 200 periodos (1h, Binance)", "USDT"),
        "ema200_status_1h": ("Posicao do preco frente a EMA 200 de 1h (ACIMA/ABAIXO)", "categorica"),
        "ema200_4h": ("Media Movel Exponencial de 200 periodos (4h)", "USDT"),
        "ema200_status_4h": ("Posicao do preco frente a EMA 200 de 4h (ACIMA/ABAIXO)", "categorica"),
        "ema200_bingx_1h": ("Media Movel Exponencial de 200 periodos (1h, BingX)", "USDT"),
        "ema200_status_bingx": ("Posicao do preco frente a EMA 200 de 1h na BingX", "categorica"),
        "stoch_k_15m": ("Oscilador Estocastico linha %K no grafico de 15 min", "0 a 100"),
        "stoch_d_15m": ("Oscilador Estocastico linha %D no grafico de 15 min", "0 a 100"),
        "stoch_crossover_15m": ("Cruzamento entre %K e %D no 15m (K_ACIMA_D/K_ABAIXO_D)", "categorica"),
        "stoch_k_4h": ("Oscilador Estocastico linha %K no grafico de 4h", "0 a 100"),
        "stoch_d_4h": ("Oscilador Estocastico linha %D no grafico de 4h", "0 a 100"),
        "vol_ratio_1h": ("Razao entre volume atual e media de volume de 20 periodos (1h)", "razao"),
        "smc_status": ("Regime de microestrutura/Smart Money (STABLE, STOP_HUNT_*, ABSORPTION)", "categorica"),
        "pressao_compra": ("Percentual de liquidez compradora no livro de ofertas (100 niveis)", "%"),
        "pressao_venda": ("Percentual de liquidez vendedora no livro de ofertas (100 niveis)", "%"),
        "status_imbalance": ("Classificacao do desequilibrio do livro de ofertas", "categorica"),
        "prob_fakeout": ("Indice heuristico de risco de falso rompimento", "%"),
        "fng_valor": ("Indice Fear & Greed (constante no periodo coletado)", "0 a 100"),
        "fng_classificacao": ("Classificacao textual do Fear & Greed (constante)", "categorica"),
        "sentimento_geral": ("Classificacao de sentimento geral (constante)", "categorica"),
        "funding_rate": ("Taxa de financiamento de contratos perpetuos (Binance)", "%"),
        "funding_status": ("Status textual do funding rate (constante/nulo)", "categorica"),
        "oi_change_pct_5m": ("Variacao percentual do Open Interest em 5 minutos", "%"),
        "oi_tendencia": ("Tendencia categorica do Open Interest", "categorica"),
        "coinalyze_oi_atual": ("Open Interest agregado atual em unidades de ADA (Coinalyze)", "ADA"),
        "coinalyze_funding": ("Funding rate agregado (Coinalyze, 100x funding_rate)", "% x 100"),
        "coinalyze_liquidacoes": ("Indicador agregado de liquidacoes/hit-rate (Coinalyze)", "%"),
        "poc_price": ("Point of Control do Volume Profile (168h)", "USDT"),
        "vah": ("Value Area High do Volume Profile (168h)", "USDT"),
        "val": ("Value Area Low do Volume Profile (168h)", "USDT"),
        "price_status": ("Posicao do preco em relacao a area de valor (VALOR/DESCONTO/PREMIO)", "categorica"),
        "poc_distance_pct": ("Distancia percentual do preco atual ao POC", "%"),
        "cvd_dominante": ("Lado dominante no Cumulative Volume Delta (1h)", "categorica"),
        "cvd_tipo": ("Confirmacao ou divergencia entre preco e CVD", "categorica"),
        "cvd_buy_pct": ("Percentual de volume agressor de compra (CVD 1h)", "%"),
        "cvd_sell_pct": ("Percentual de volume agressor de venda (CVD 1h)", "%"),
        "cvd_delta_ultimo": ("Saldo liquido de volume (compra - venda) no ultimo candle 1h", "ADA"),
        "divergence_bias": ("Vies agregado de divergencias multi-timeframe", "categorica"),
        "divergence_score": ("Escore numerico de divergencias (positivo bullish, negativo bearish)", "pontos"),
        "bsl_count": ("Quantidade de zonas de liquidez Buy-Side Liquidity acima do preco", "contagem"),
        "ssl_count": ("Quantidade de zonas de liquidez Sell-Side Liquidity abaixo do preco", "contagem"),
        "bsl_price": ("Preco da maior piscina BSL acima do preco (extraido de maior_bsl)", "USDT"),
        "bsl_dist_pct": ("Distancia percentual ate a maior piscina BSL", "%"),
        "bsl_usd_est": ("Volume estimado em USD na maior piscina BSL", "USD"),
        "ssl_price": ("Preco da maior piscina SSL abaixo do preco (extraido de maior_ssl)", "USDT"),
        "ssl_dist_pct": ("Distancia percentual ate a maior piscina SSL", "%"),
        "ssl_usd_est": ("Volume estimado em USD na maior piscina SSL", "USD"),
        "fibonacci_touching_key": ("Indicador binario de toque em nivel Fibonacci (constante = 0)", "binaria"),
        "fibonacci_nearest_ratio": ("Nivel Fibonacci mais proximo (100% nulo no periodo)", "adimensional"),
        "fibonacci_nearest_price": ("Preco do nivel Fibonacci mais proximo (100% nulo)", "USDT"),
        "muros_suspeitos_pct": ("Percentual de muros de book classificados como spoofing", "%"),
        "muros_reais_pct": ("Percentual de muros de book persistentes (reais)", "%"),
        "vanished_count": ("Numero de muros de liquidez que desapareceram desde o snapshot anterior", "contagem"),
        "whale_delta": ("Saldo liquido de grandes ordens (whales) nas ultimas 1000 negociacoes", "USD"),
        "whale_behavior": ("Classificacao do fluxo de grandes ordens", "categorica"),
        "biggest_trade_usd": ("Valor da maior negociacao individual recente", "USD"),
        "biggest_trade_side": ("Lado agressor da maior negociacao recente (buy/sell)", "categorica"),
        "asian_zone": ("Posicao do preco em relacao ao intervalo da sessao asiatica", "categorica"),
        "asian_bias": ("Vies do Asian Range (mapeamento 1-para-1 com asian_zone)", "categorica"),
        "asian_high": ("Maxima da sessao asiatica", "USDT"),
        "asian_low": ("Minima da sessao asiatica", "USDT"),
        "asian_range_pct": ("Amplitude percentual da sessao asiatica", "%"),
        "asian_raid_price": ("Nivel alvo de varredura de liquidez asiatica", "USDT"),
        "asian_raid_type": ("Tipo de varredura esperada (RAID_BSL/RAID_SSL)", "categorica"),
        "squeeze_on_1h": ("Indicador binario de Bollinger Squeeze ativo no 1h", "binaria"),
        "squeeze_on_4h": ("Indicador binario de Bollinger Squeeze ativo no 4h", "binaria"),
        "momentum_1h": ("Direcao binaria do momentum no 1h", "binaria"),
        "momentum_4h": ("Direcao binaria do momentum no 4h", "binaria"),
        "consecutive_sq": ("Numero de candles consecutivos em Bollinger Squeeze", "contagem"),
        "compression_ratio_1h": ("Razao entre largura das Bandas de Bollinger e Canal de Keltner (1h)", "razao"),
        "btc_dominance": ("Dominancia de mercado do Bitcoin (BTC.D)", "%"),
        "macro_verdict": ("Classificacao do regime macro de correlacao cripto", "categorica"),
        "ethbtc_change_24h": ("Variacao percentual do par ETH/BTC em 24 horas", "%"),
        "btc_eth_pearson": ("Correlacao de Pearson entre BTC e ETH", "-1 a 1"),
        "parity_ema200_status": ("Posicao da paridade ADA/BTC frente a EMA 200", "categorica"),
        "parity_rsi": ("RSI da paridade ADA/BTC", "0 a 100"),
        "open_1h": ("Preco de abertura do candle de 1 hora", "USDT"),
        "high_1h": ("Preco maximo do candle de 1 hora", "USDT"),
        "low_1h": ("Preco minimo do candle de 1 hora", "USDT"),
        "close_1h": ("Preco de fechamento/atual do candle de 1 hora (referencia do alvo)", "USDT"),
        "open_4h": ("Preco de abertura do candle de 4 horas", "USDT"),
        "high_4h": ("Preco maximo do candle de 4 horas", "USDT"),
        "low_4h": ("Preco minimo do candle de 4 horas", "USDT"),
        "close_4h": ("Preco de fechamento/atual do candle de 4 horas", "USDT"),
        "rsi_1h_lag30m": ("RSI 1h observado no snapshot anterior (t - 30 min)", "0 a 100"),
        "cvd_buy_pct_lag30m": ("Percentual de compra CVD observado 30 min antes (t - 30 min)", "%"),
        "close_1h_lag30m": ("Preco close_1h observado 30 min antes (t - 30 min)", "USDT"),
        "target_2h": ("VARIAVEL ALVO: regime direcional em t+2h (Alta > +0.5%, Baixa < -0.5%, Neutro entre [-0.5%, +0.5%])", "3 classes"),
    }

    lines = [
        "# Dicionario de Dados — `ada_snapshots_v1.csv`",
        "",
        f"- **Ativo:** Cardano (`ADA/USDT`)",
        f"- **Periodo congelado (v1):** `{df_final['timestamp'].min()}` ate `{df_final['timestamp'].max()}` (UTC)",
        f"- **Dimensoes:** {df_final.shape[0]} instancias x {df_final.shape[1]} colunas",
        f"- **Frequencia nominal:** 30 minutos (coleta via APIs publicas Binance, BingX e Coinalyze)",
        f"- **Alvo (`target_2h`):** variacao percentual de `close_1h` exatamente 2 horas a frente (tolerancia +/-{TOLERANCE_MIN} min), limiar `theta = {THRESHOLD_PCT}%`.",
        "",
        "| Coluna | Tipo | Faltantes (%) | Unidade / Dominio | Descricao |",
        "|---|---|---:|---|---|",
    ]
    for col in df_final.columns:
        dtype = str(df_final[col].dtype)
        miss = df_final[col].isna().mean() * 100
        desc, unit = descricoes.get(col, ("Indicador coletado via API publica", "-"))
        lines.append(f"| `{col}` | `{dtype}` | {miss:.2f}% | {unit} | {desc} |")

    with open(DICT_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Dicionario de dados salvo em: {DICT_OUT}")


if __name__ == "__main__":
    main()
