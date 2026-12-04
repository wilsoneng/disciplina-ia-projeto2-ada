"""Gerador programatico do notebook P2_ADA.ipynb (Projeto 2 · Cardano ADA/USDT).

Uso:
    python3 build_notebook.py              -> gera P2_ADA.ipynb (RODAR_BUSCAS=True)
    python3 build_notebook.py --modo-false -> gera P2_ADA_modoFalse.ipynb (RODAR_BUSCAS=False)
"""

import argparse
import os
import nbformat as nbf


def montar_celulas(rodar_buscas: bool = True):
    celulas = []

    def md(texto: str):
        celulas.append(nbf.v4.new_markdown_cell(texto.strip() + "\n"))

    def code(texto: str):
        celulas.append(nbf.v4.new_code_cell(texto.strip() + "\n"))

    # ------------------------------------------------------------------
    # CABECALHO
    # ------------------------------------------------------------------
    md(
        """
# Projeto 2 · Comparacao de Modelos Supervisionados · Cardano (ADA/USDT)

**Disciplina:** Inteligencia Artificial · POLI/UPE · Prof. Emmanuel Andrade  
**Autor:** Wilson Estelito  
**Tarefa:** Classificacao supervisionada do regime direcional de curto prazo (`target_2h`: *Baixa*, *Neutro*, *Alta*, limiar `0,5%` duas horas a frente) a partir de indicadores quantitativos de tendencia, oscilacao, microestrutura (fluxo de ordens / book) e volatilidade.  
**Modelos (dos Editais P1 e P2):** `DummyClassifier` (baseline), `LogisticRegression` (linear regularizada), `RandomForestClassifier` (arvores) e `MLPClassifier` (rede neural do P1).  
**Reducao de dimensionalidade:** `PCA` (duas configuracoes obrigatorias) + **Algoritmo Genetico** de selecao de atributos (Trilha B do Projeto 1).

## Como executar este notebook
- `RODAR_BUSCAS = True`: executa do zero a EDA (somente no treino), validacao cruzada por grupos de dia, buscas de hiperparametros, PCA, Algoritmo Genetico, avaliacao **unica** no conjunto de teste e grava todos os CSVs em `resultados/` e figuras em `figuras/`.
- `RODAR_BUSCAS = False`: **nao** executa buscas pesadas e **nao** rele o conjunto de teste para decisoes; le os CSVs pre-computados (de `URL_RESULTADOS` publica ou da pasta local `resultados/`), reajusta apenas o modelo vencedor no treino e gera todas as tabelas e figuras em segundos.

## Regras anti-vazamento aplicadas
1. **Divisao antes da EDA:** separacao 80/20 (`random_state=42`) por **grupos de dia UTC** (`GroupShuffleSplit`) com **embargo de 2 horas** nas fronteiras entre treino e teste (impedindo sobreposicao da janela futura `t + 2h`).
2. **Estacionarizacao de precos:** todos os niveis absolutos em USD (medias moveis, VWAP, POC, Asian High/Low, OHLC) sao convertidos em **distancias percentuais relativas** ao preco atual `close_1h`, evitando memorizacao da data.
3. **Pipeline fechado:** winsorizacao de outliers (percentis do treino), imputacao pela mediana com indicador de ausencia (`add_indicator=True`), one-hot, padronizacao (`StandardScaler`) e reducao (`PCA` / mascara do `AG`) residem dentro de `sklearn.pipeline.Pipeline`.
4. **Escolha exclusivamente por CV:** o modelo final e escolhido apenas por `F1-macro` na validacao cruzada de 5 dobras (`StratifiedGroupKFold`), com `assert` garantindo que metricas de teste nao entram na selecao.
"""
    )

    # ------------------------------------------------------------------
    # 1. CONFIGURACAO
    # ------------------------------------------------------------------
    md(
        """
## 1. Configuracao

Importacao das bibliotecas, registro das versoes, chave `RODAR_BUSCAS`, URLs publicas (com fallback local automatico), paleta fixa por modelo e configuracao grafica obrigatoria (fonte minima `16 pt`, `200 dpi`).
"""
    )

    code(
        f"""
import os
import sys
import ast
import json
import time
import platform
import warnings

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from PIL import Image as PILImage
from IPython.display import display, Image as IPyImage
from matplotlib.patches import FancyBboxPatch
from scipy.stats import loguniform
from joblib import Parallel, delayed

import sklearn
from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.model_selection import (
    GroupShuffleSplit, StratifiedGroupKFold, StratifiedKFold,
    GridSearchCV, RandomizedSearchCV, validation_curve
)
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import (
    f1_score, accuracy_score, balanced_accuracy_score,
    precision_score, recall_score, roc_auc_score,
    confusion_matrix, classification_report
)

warnings.filterwarnings("ignore")

RODAR_BUSCAS = {str(rodar_buscas)}
SEED = 42
N_JOBS = min(10, max(1, (os.cpu_count() or 2) - 4))
np.random.seed(SEED)

PASTA_DADOS = "data"
PASTA_RESULTADOS = "resultados"
PASTA_FIGURAS = "figuras"
os.makedirs(PASTA_RESULTADOS, exist_ok=True)
os.makedirs(PASTA_FIGURAS, exist_ok=True)

# URLs publicas no GitHub (carregamento direto no Google Colab sem arquivos locais)
URL_DADOS = "https://raw.githubusercontent.com/wilsoneng/disciplina-ia-projeto2-ada/main/data/ada_snapshots_v1.csv"
URL_RESULTADOS = "https://raw.githubusercontent.com/wilsoneng/disciplina-ia-projeto2-ada/main/resultados/"

CLASSES = ["Baixa", "Neutro", "Alta"]
CLASSES_INT = [0, 1, 2]
MAPA_CLASSE = {{"Baixa": 0, "Neutro": 1, "Alta": 2}}
MAPA_INV = {{0: "Baixa", 1: "Neutro", 2: "Alta"}}
MODELOS = ["LogisticRegression", "RandomForest", "MLP"]
COR = {{
    "Baseline": "#111111",
    "LogisticRegression": "#0072B2",
    "RandomForest": "#D55E00",
    "MLP": "#009E73",
}}

plt.rcParams.update({{
    "font.size": 16,
    "axes.titlesize": 20,
    "axes.labelsize": 18,
    "xtick.labelsize": 16,
    "ytick.labelsize": 16,
    "legend.fontsize": 16,
    "lines.linewidth": 2.5,
    "savefig.dpi": 200,
}})


def caminho_csv(nome):
    return os.path.join(PASTA_RESULTADOS, nome)


def ler_dados():
    if not URL_DADOS.startswith("COLE_AQUI"):
        print(f"Carregando dataset via URL publica: {{URL_DADOS}}")
        return pd.read_csv(URL_DADOS)
    local = os.path.join(PASTA_DADOS, "ada_snapshots_v1.csv")
    if not os.path.exists(local):
        raise FileNotFoundError(f"Dataset local '{{local}}' nao encontrado e URL_DADOS nao configurada.")
    print(f"[AVISO] URL_DADOS ainda e placeholder; lendo '{{local}}' localmente.")
    return pd.read_csv(local)


def ler_csv(nome):
    if not URL_RESULTADOS.startswith("COLE_AQUI"):
        url = URL_RESULTADOS.rstrip("/") + "/" + nome
        return pd.read_csv(url)
    local = caminho_csv(nome)
    if not os.path.exists(local):
        raise FileNotFoundError(
            f"Arquivo '{{local}}' nao encontrado. Execute com RODAR_BUSCAS=True ou configure URL_RESULTADOS."
        )
    print(f"[AVISO] URL_RESULTADOS ainda e placeholder; lendo '{{local}}' localmente.")
    return pd.read_csv(local)


def salvar_fig(nome):
    destino = os.path.join(PASTA_FIGURAS, nome + ".png")
    plt.savefig(destino, bbox_inches="tight", dpi=200)
    plt.close()
    display(IPyImage(filename=destino))


print(f"Python {{platform.python_version()}} | NumPy {{np.__version__}} | Pandas {{pd.__version__}}")
print(f"scikit-learn {{sklearn.__version__}} | Matplotlib {{matplotlib.__version__}}")
print(f"RODAR_BUSCAS={{RODAR_BUSCAS}} | SEED={{SEED}} | N_JOBS={{N_JOBS}} (CPUs disponiveis: {{os.cpu_count()}})")
"""
    )

    # ------------------------------------------------------------------
    # 2. CARGA DOS DADOS
    # ------------------------------------------------------------------
    md(
        """
## 2. Carga dos dados

Carregamento do dataset congelado `ada_snapshots_v1.csv` (coleta real a cada 30 minutos das APIs publicas Binance, BingX e Coinalyze, entre 03/10/2026 e 03/12/2026). Aqui realizamos apenas checagens estruturais (dimensoes, tipos, parse temporal, duplicatas e resumo do dicionario de dados), sem extrair estatisticas do conjunto de teste.
"""
    )

    code(
        """
df_raw = ler_dados()
df_raw["timestamp_dt"] = pd.to_datetime(df_raw["timestamp"])
df_raw = df_raw.sort_values("timestamp_dt").reset_index(drop=True)

assert df_raw["timestamp_dt"].is_monotonic_increasing, "Timestamps nao estao ordenados!"
assert df_raw["timestamp"].duplicated().sum() == 0, "Existem timestamps duplicados!"
assert df_raw["target_2h"].isna().sum() == 0, "Existem linhas sem alvo!"

print(f"Formato do dataset: {df_raw.shape[0]} instancias x {df_raw.shape[1] - 1} colunas originais")
print(f"Periodo UTC: {df_raw['timestamp_dt'].min()} ate {df_raw['timestamp_dt'].max()}")
print(f"Dias distintos de calendario: {df_raw['timestamp_dt'].dt.date.nunique()}")

gaps_min = df_raw["timestamp_dt"].diff().dt.total_seconds() / 60.0
print(f"Intervalo mediano: {gaps_min.median():.1f} min | Lacunas > 35 min: {(gaps_min > 35).sum()} | Maior lacuna: {gaps_min.max():.1f} min")

print("\\nPrimeiras 5 linhas (amostra de colunas):")
cols_preview = ["timestamp", "close_1h", "rsi_1h", "adx", "cvd_buy_pct", "squeeze_on_1h", "btc_dominance", "target_2h"]
display(df_raw[cols_preview].head())

print("\\nContagem de tipos de coluna:")
print(df_raw.drop(columns=["timestamp_dt"]).dtypes.value_counts())

resumo_grupos = pd.DataFrame([
    ("Identificadores / Tempo", "id, timestamp, ativo", "controle / ciclo horario", "removidos antes do modelo (exceto hora ciclica)"),
    ("Tendencia e Preco (USD)", "open/high/low/close (1h/4h), ema9/sma21/ema200, vwap, poc/vah/val, asian_high/low, bsl/ssl_price", "USDT", "convertidos em distancia % relativa a close_1h"),
    ("Osciladores e Forca", "rsi_1h/4h/bingx, mfi, adx, plus_di, minus_di, stoch_k/d (15m/4h), parity_rsi", "0 a 100", "mantidos (com analise de redundancia)"),
    ("Fluxo e Microestrutura", "cvd_buy_pct, cvd_delta_ultimo, pressao_compra, vol_ratio_1h, bsl/ssl_count/dist/usd, muros_*, whale_*", "%, ADA, USD, contagem", "mantidos; ausencias de zonas viram indicador binario"),
    ("Volatilidade e Macro", "squeeze_on_1h/4h, consecutive_sq, compression_ratio_1h, asian_range_pct, funding_rate, oi_change_pct_5m, btc_dominance", "%, razao, binaria", "outliers extremos limitados pelo treino"),
    ("Categoricas de Regime", "smc_status, status_imbalance, oi_tendencia, price_status, cvd_dominante/tipo, divergence_bias, asian_zone, macro_verdict, ...", "nominal", "OneHotEncoder dentro do Pipeline"),
    ("Alvo (target_2h)", "Variacao de close_1h em t+2h com limiar +/-0,5%", "Baixa / Neutro / Alta", "variavel resposta (3 classes)"),
], columns=["Grupo", "Principais Colunas", "Unidade", "Destino no Pipeline"])
display(resumo_grupos)
"""
    )

    # ------------------------------------------------------------------
    # 3. ANALISE EXPLORATORIA (APOS DIVISAO PRELIMINAR, SOMENTE NO TREINO)
    # ------------------------------------------------------------------
    md(
        """
## 3. Analise exploratoria (estritamente no treino)

Para impedir qualquer vazamento de informacao na escolha de tratamentos ou inspecao de correlacoes, realizamos a divisao preliminar de indices **antes** da analise exploratoria, agrupando por dia UTC (`GroupShuffleSplit`, 20% teste, semente 42) e aplicando **embargo de 2 horas** nas fronteiras entre treino e teste. Todas as estatisticas e figuras desta secao usam **apenas** o subconjunto de treino.
"""
    )

    code(
        """
# Agrupamento por dia UTC (conforme Secao 4.3.3 do edital: evitar vazamento entre snapshots vizinhos)
grupos_dia = df_raw["timestamp_dt"].dt.strftime("%Y-%m-%d").values
gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
idx_tr_raw, idx_te = next(gss.split(df_raw, df_raw["target_2h"], groups=grupos_dia))

# Embargo temporal de 2 horas nas fronteiras treino <-> teste:
# remove do treino qualquer linha cujo alvo [t, t+2h] encoste em algum timestamp de teste
ts_all = df_raw["timestamp_dt"]
ts_te_arr = ts_all.iloc[idx_te].sort_values().values
ts_tr_series = ts_all.iloc[idx_tr_raw]

mask_embargo = np.ones(len(idx_tr_raw), dtype=bool)
for pos, t_val in enumerate(ts_tr_series.values):
    # Verifica se existe algum timestamp de teste no intervalo (t_val - 2h, t_val + 2h]
    lo = t_val - np.timedelta64(2, "h")
    hi = t_val + np.timedelta64(2, "h")
    j = np.searchsorted(ts_te_arr, lo, side="right")
    if j < len(ts_te_arr) and ts_te_arr[j] <= hi:
        mask_embargo[pos] = False

idx_tr = idx_tr_raw[mask_embargo]
n_embargadas = int((~mask_embargo).sum())

assert len(set(grupos_dia[idx_tr]).intersection(set(grupos_dia[idx_te]))) == 0, "Dias repetidos entre treino e teste!"

df_tr_eda = df_raw.iloc[idx_tr].copy()
print(f"Divisao preliminar: treino bruto={len(idx_tr_raw)} -> apos embargo 2h={len(idx_tr)} ({n_embargadas} linhas de fronteira removidas)")
print(f"Conjunto de teste reservado (intocado ate Secao 9): {len(idx_te)} instancias ({len(idx_te)/len(df_raw)*100:.1f}%, {len(set(grupos_dia[idx_te]))} dias inteiros)")

# --- F1. Distribuicao do alvo (somente treino) ---
vc = df_tr_eda["target_2h"].value_counts().reindex(CLASSES)
pct = vc / len(df_tr_eda) * 100

fig, ax = plt.subplots(figsize=(9, 5.5))
cores_cls = ["#D55E00", "#7F7F7F", "#009E73"]
barras = ax.bar(CLASSES, vc.values, color=cores_cls, edgecolor="#222222", linewidth=1.2)
for b, cnt, p in zip(barras, vc.values, pct.values):
    ax.text(b.get_x() + b.get_width() / 2, cnt + 15, f"{cnt}\\n({p:.1f}%)", ha="center", va="bottom", fontweight="bold")
ax.set_title("F1. Distribuicao do alvo target_2h no treino (n = " + str(len(df_tr_eda)) + ")")
ax.set_xlabel("Classe direcional em t + 2h (limiar +/-0,5%)")
ax.set_ylabel("Numero de snapshots")
ax.set_ylim(0, vc.max() * 1.22)
ax.grid(axis="y", alpha=0.3)
salvar_fig("F1_distribuicao_alvo")

# --- Checagem de faltantes, constantes e valores extremos no treino ---
miss_tr = (df_tr_eda.drop(columns=["timestamp_dt"]).isna().mean() * 100).sort_values(ascending=False)
print("\\nTop 15 colunas com faltantes no treino (%):")
print(miss_tr[miss_tr > 0].head(15).round(2).to_string())

const_cols = [c for c in df_tr_eda.columns if c != "timestamp_dt" and df_tr_eda[c].nunique(dropna=True) <= 1]
print(f"\\nColunas constantes ou 100% nulas no treino ({len(const_cols)}): {const_cols}")

print("\\nChecagem de valores extremos notaveis no treino:")
for c in ["oi_change_pct_5m", "cvd_delta_ultimo", "vol_ratio_1h", "whale_delta", "close_1h"]:
    s = df_tr_eda[c].dropna()
    print(f"  {c:20s}: min={s.min():.4f} | p01={s.quantile(0.01):.4f} | p50={s.median():.4f} | p99={s.quantile(0.99):.4f} | max={s.max():.4f}")

# --- Redundancias e Correlacao no treino (usando precos convertidos em distancia %) ---
eda_num = pd.DataFrame(index=df_tr_eda.index)
p_ref = df_tr_eda["close_1h"]
eda_num["dist_ema9_1h"] = (p_ref - df_tr_eda["ema9_1h"]) / df_tr_eda["ema9_1h"] * 100
eda_num["dist_sma21_1h"] = (p_ref - df_tr_eda["sma21_1h"]) / df_tr_eda["sma21_1h"] * 100
eda_num["dist_ema200_1h"] = (p_ref - df_tr_eda["ema200_1h"]) / df_tr_eda["ema200_1h"] * 100
eda_num["dist_vwap"] = (p_ref - df_tr_eda["vwap"]) / df_tr_eda["vwap"] * 100
eda_num["dist_vwap_bx"] = (p_ref - df_tr_eda["vwap_bingx"]) / df_tr_eda["vwap_bingx"] * 100
for col in [
    "rsi_1h", "rsi_bingx_1h", "rsi_4h", "mfi", "adx", "plus_di", "minus_di",
    "stoch_k_15m", "stoch_d_15m", "cvd_buy_pct", "cvd_sell_pct",
    "pressao_compra", "pressao_venda", "funding_rate", "coinalyze_funding",
    "poc_distance_pct", "asian_range_pct", "compression_ratio_1h", "btc_dominance", "parity_rsi"
]:
    eda_num[col] = df_tr_eda[col]

corr_mat = eda_num.corr(method="spearman")
pares_red = []
cols_c = list(corr_mat.columns)
for i in range(len(cols_c)):
    for j in range(i + 1, len(cols_c)):
        val = corr_mat.iloc[i, j]
        if abs(val) >= 0.80:
            pares_red.append((cols_c[i], cols_c[j], round(val, 3)))
pares_red = sorted(pares_red, key=lambda x: abs(x[2]), reverse=True)
print(f"\\nPares altamente correlacionados no treino (|Spearman| >= 0,80): {len(pares_red)} pares")
for a, b, v in pares_red[:15]:
    print(f"  {a:18s} <-> {b:18s} : rho = {v:+.3f}")

# --- F2a. Mapa de correlacao (Spearman, somente treino) ---
fig, ax = plt.subplots(figsize=(13, 10))
im = ax.imshow(corr_mat.values, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
ax.set_xticks(range(len(cols_c)))
ax.set_yticks(range(len(cols_c)))
ax.set_xticklabels(cols_c, rotation=90, fontsize=16)
ax.set_yticklabels(cols_c, fontsize=16)
cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label("Correlacao de Spearman", fontsize=16)
ax.set_title("F2a. Mapa de correlacao dos indicadores no treino (redundancia)")
salvar_fig("F2a_correlacao")

# --- F2b. Relacao de indicadores-chave e regime de preco no treino ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

# Painel esquerdo: Evolucao do preco no treino (mostra tendencia de queda de ~50%)
axes[0].plot(df_tr_eda["timestamp_dt"], df_tr_eda["close_1h"], color="#0072B2", linewidth=2.0)
axes[0].set_title("Queda do preco absoluto no treino")
axes[0].set_xlabel("Data (UTC)")
axes[0].set_ylabel("Preco close_1h (USDT)")
axes[0].tick_params(axis="x", rotation=30)
axes[0].grid(alpha=0.3)

# Painel direito: Distribuicao de RSI 1h por classe alvo no treino
dados_box = [df_tr_eda.loc[df_tr_eda["target_2h"] == c, "rsi_1h"].dropna().values for c in CLASSES]
bp = axes[1].boxplot(dados_box, patch_artist=True, medianprops=dict(color="black", linewidth=2.5))
axes[1].set_xticks([1, 2, 3])
axes[1].set_xticklabels(CLASSES)
for patch, cor in zip(bp["boxes"], cores_cls):
    patch.set_facecolor(cor)
    patch.set_alpha(0.7)
axes[1].set_title("RSI 1h por classe alvo no treino")
axes[1].set_xlabel("Classe alvo (t + 2h)")
axes[1].set_ylabel("RSI 1h (0 a 100)")
axes[1].grid(axis="y", alpha=0.3)

fig.suptitle("F2b. Regime de preco e comportamento do RSI por classe no treino", fontsize=20, y=1.02)
plt.tight_layout()
salvar_fig("F2b_eda_indicadores")
"""
    )

    md(
        """
### Principais achados da Analise Exploratoria e decisoes ligadas
1. **Desbalanceamento moderado do alvo (`~46% Neutro`, `~29% Baixa`, `~25% Alta`):** justifica `F1-macro` como metrica principal de otimizacao e avaliacao (e testar `class_weight='balanced'` na busca de hiperparametros).
2. **Forte tendencia de queda do preco absoluto (`~0,28 -> ~0,13 USDT`, queda de ~50%):** manter precos absolutos (EMAs, VWAP, POC, OHLC) faria o modelo memorizar a data. **Decisao:** converter todos os niveis de preco em distancias percentuais relativas a `close_1h` e descartar os precos absolutos.
3. **Colunas constantes, 100% nulas e redundancias exatas:** 7 colunas nao tem variancia (`ativo`, `fng_*`, `sentimento_geral`, `funding_status`, `fibonacci_*`); `asian_bias` e copia 1-para-1 de `asian_zone`; `coinalyze_funding = 100 * funding_rate`; `pressao_venda = 100 - pressao_compra`; `cvd_sell_pct = 100 - cvd_buy_pct`. **Decisao:** remover duplicatas exatas e constantes antes do ajuste.
4. **Alta colinearidade entre grupos de indicadores (`|rho| > 0,85`):** `rsi_1h`/`rsi_bingx_1h`, `dist_vwap`/`dist_vwap_bx`, `stoch_k_15m`/`stoch_d_15m`, `dist_ema9`/`dist_sma21`. **Decisao:** base ideal para comparar `PCA` e selecao de atributos via **Algoritmo Genetico**.
5. **Faltantes informativos e valores extremos:** `bsl_*` (~27%) e `ssl_*` (~40%) faltam quando nao ha piscina de liquidez detectada; variaveis de fluxo (`cvd_delta_ultimo`, `vol_ratio_1h`, `whale_delta` e `oi_change_pct_5m`) apresentam caudas longas. **Decisao:** usar `SimpleImputer(median, add_indicator=True)` (transformando ausencia de zona em sinal) e winsorizacao nos percentis `[0,5%; 99,5%]` ajustados exclusivamente no treino.
"""
    )

    # ------------------------------------------------------------------
    # 4. DIVISAO DOS DADOS
    # ------------------------------------------------------------------
    md(
        """
## 4. Divisao dos dados e esquema de validacao cruzada

Materializamos `X_tr`, `y_tr` e `g_tr` (grupos de dia UTC) mantendo o conjunto de teste separado ate a Secao 9. Todas as decisoes (engenharia de atributos, hiperparametros, PCA, Algoritmo Genetico e escolha do modelo final) sao tomadas via **`StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`** dentro do treino.
"""
    )

    code(
        """
X_tr = df_raw.iloc[idx_tr].drop(columns=["target_2h", "timestamp_dt"]).reset_index(drop=True)
y_tr = df_raw.iloc[idx_tr]["target_2h"].map(MAPA_CLASSE).astype(int).reset_index(drop=True)
g_tr = grupos_dia[idx_tr]

# Conjunto de teste reservado (somente lido na Secao 9)
_X_te_reservado = df_raw.iloc[idx_te].drop(columns=["target_2h", "timestamp_dt"]).reset_index(drop=True)
_y_te_reservado = df_raw.iloc[idx_te]["target_2h"].map(MAPA_CLASSE).astype(int).reset_index(drop=True)
_g_te_reservado = grupos_dia[idx_te]

cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)

print(f"Treino: X_tr={X_tr.shape} | Dias distintos={len(np.unique(g_tr))}")
print("Distribuicao por dobra (StratifiedGroupKFold, 5 partes por dia UTC):")
for fold, (tr_i, va_i) in enumerate(cv.split(X_tr, y_tr, g_tr), start=1):
    dist = y_tr.iloc[va_i].map(MAPA_INV).value_counts(normalize=True).reindex(CLASSES) * 100
    n_dias = len(np.unique(g_tr[va_i]))
    print(f"  Dobra {fold}: n_val={len(va_i):3d} ({n_dias:2d} dias) | Baixa={dist['Baixa']:.1f}% | Neutro={dist['Neutro']:.1f}% | Alta={dist['Alta']:.1f}%")
"""
    )

    # ------------------------------------------------------------------
    # 5. TRATAMENTO E ENGENHARIA DE ATRIBUTOS
    # ------------------------------------------------------------------
    md(
        """
## 5. Tratamento e engenharia de atributos

Encapsulamos todo o tratamento e a engenharia de atributos dentro de transformadores compativeis com `sklearn.pipeline.Pipeline`:
- **`PreprocessadorADA`:** descarta identificadores, constantes e redundancias exatas; converte todos os niveis de preco em distancias percentuais relativas a `close_1h`; aprende limites de winsorizacao `[0,5%; 99,5%]` exclusivamente no `.fit()`; e, quando `usar_engenharia=True`, cria **9 atributos derivados** (ciclo horario `hora_sin`/`hora_cos`, `razao_pressao`, `spread_di`, `candle_body_pct`, `candle_range_pct`, `delta_rsi_30m`, `delta_cvd_30m`, `ret_passado_30m`).
- **`ColumnTransformer`:** aplica `SimpleImputer(strategy='median', add_indicator=True)` + `StandardScaler()` nas numericas e `SimpleImputer(strategy='most_frequent')` + `OneHotEncoder(handle_unknown='ignore')` nas 16 categoricas. Mesmo para regimes com ordem qualitativa (como `divergence_bias` e `oi_tendencia`), optou-se por codificacao *one-hot* porque a distancia entre niveis no mercado financeiro nao e necessariamente uniforme (Aula 11, slide 23), evitando impor linearidade artificial aos pesos da Regressao Logistica e da MLP.

Ao final da secao, medimos o efeito dos novos atributos nos 3 modelos padrao na validacao cruzada de 5 dobras.
"""
    )

    code(
        """
COLUNAS_DESCARTAR = [
    "id", "ativo", "timestamp",
    # Constantes ou 100% nulas na base
    "fng_valor", "fng_classificacao", "sentimento_geral",
    "funding_status", "fibonacci_touching_key",
    "fibonacci_nearest_ratio", "fibonacci_nearest_price",
    # Redundancias exatas (100% colineares ou 1-para-1)
    "asian_bias",          # 1-para-1 com asian_zone
    "coinalyze_funding",   # exatamente 100 * funding_rate
    "pressao_venda",       # exatamente 100 - pressao_compra
    "cvd_sell_pct",        # exatamente 100 - cvd_buy_pct
    "ema200_status_bingx", # quase identica a ema200_status_1h
    # Defasagens brutas usadas apenas para calcular deltas
    "rsi_1h_lag30m", "cvd_buy_pct_lag30m", "close_1h_lag30m",
]

PRECOS_PARA_DISTANCIA = [
    "vwap", "vwap_bingx", "ema9_1h", "sma21_1h",
    "ema200_1h", "ema200_4h", "ema200_bingx_1h",
    "poc_price", "vah", "val", "asian_high", "asian_low",
    "asian_raid_price", "bsl_price", "ssl_price",
]

OHLC_BRUTOS = [
    "open_1h", "high_1h", "low_1h", "close_1h",
    "open_4h", "high_4h", "low_4h", "close_4h",
]

COLUNAS_CATEGORICAS = [
    "ema200_status_1h", "ema200_status_4h", "stoch_crossover_15m",
    "smc_status", "status_imbalance", "oi_tendencia", "price_status",
    "cvd_dominante", "cvd_tipo", "divergence_bias", "whale_behavior",
    "biggest_trade_side", "asian_zone", "asian_raid_type",
    "macro_verdict", "parity_ema200_status",
]


class PreprocessadorADA(BaseEstimator, TransformerMixin):
    \"\"\"Converte precos absolutos em distancias %, cria atributos derivados e aplica winsorizacao no treino.\"\"\"

    def __init__(self, usar_engenharia=True, winsor_q=0.005):
        self.usar_engenharia = usar_engenharia
        self.winsor_q = winsor_q

    def _transform_tabela(self, X):
        df = X.copy()
        p = df["close_1h"].astype(float).replace(0, np.nan)

        # 1. Estacionarizacao: precos absolutos -> distancia percentual relativa a close_1h
        for col in PRECOS_PARA_DISTANCIA:
            if col in df.columns:
                ref = df[col].astype(float).replace(0, np.nan)
                df[f"dist_{col}_pct"] = (p - ref) / ref * 100.0

        # Posicao relativa dentro do candle 4h (sempre estacionaria)
        if "high_4h" in df.columns and "low_4h" in df.columns:
            df["range_4h_pct"] = (df["high_4h"] - df["low_4h"]) / p * 100.0

        # 2. Engenharia de atributos (Secao 4.5 do edital)
        if self.usar_engenharia:
            ts = pd.to_datetime(df["timestamp"])
            hora_dec = ts.dt.hour + ts.dt.minute / 60.0
            df["hora_sin"] = np.sin(2.0 * np.pi * hora_dec / 24.0)
            df["hora_cos"] = np.cos(2.0 * np.pi * hora_dec / 24.0)

            pv = (100.0 - df["pressao_compra"]).clip(lower=1.0)
            df["razao_pressao"] = df["pressao_compra"] / pv
            df["spread_di"] = df["plus_di"] - df["minus_di"]
            df["candle_body_pct"] = (df["close_1h"] - df["open_1h"]) / df["open_1h"].replace(0, np.nan) * 100.0
            df["candle_range_pct"] = (df["high_1h"] - df["low_1h"]) / p * 100.0
            df["delta_rsi_30m"] = df["rsi_1h"] - df["rsi_1h_lag30m"]
            df["delta_cvd_30m"] = df["cvd_buy_pct"] - df["cvd_buy_pct_lag30m"]
            df["ret_passado_30m"] = (p / df["close_1h_lag30m"].replace(0, np.nan) - 1.0) * 100.0

        # 3. Remover colunas brutas descartadas e precos absolutos em USD
        drop_now = [c for c in (COLUNAS_DESCARTAR + PRECOS_PARA_DISTANCIA + OHLC_BRUTOS) if c in df.columns]
        df = df.drop(columns=drop_now)
        return df

    def fit(self, X, y=None):
        df = self._transform_tabela(X)
        self.cat_cols_ = [c for c in COLUNAS_CATEGORICAS if c in df.columns]
        self.num_cols_ = [c for c in df.columns if c not in self.cat_cols_]
        self.bounds_ = {}
        for c in self.num_cols_:
            s = pd.to_numeric(df[c], errors="coerce").dropna()
            if len(s) > 0:
                lo = float(s.quantile(self.winsor_q))
                hi = float(s.quantile(1.0 - self.winsor_q))
                self.bounds_[c] = (lo, hi)

        # ColumnTransformer ajustado estritamente no treino
        num_pipe = Pipeline([
            ("imp", SimpleImputer(strategy="median", add_indicator=True)),
            ("scaler", StandardScaler()),
        ])
        cat_pipe = Pipeline([
            ("imp", SimpleImputer(strategy="most_frequent")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ])
        self.ct_ = ColumnTransformer([
            ("num", num_pipe, self.num_cols_),
            ("cat", cat_pipe, self.cat_cols_),
        ])

        df_clip = self._apply_clip(df)
        self.ct_.fit(df_clip, y)
        self.feature_names_out_ = list(self.ct_.get_feature_names_out())
        return self

    def _apply_clip(self, df):
        df = df.copy()
        for c in self.num_cols_:
            df[c] = pd.to_numeric(df[c], errors="coerce")
            if c in self.bounds_:
                lo, hi = self.bounds_[c]
                df[c] = df[c].clip(lower=lo, upper=hi)
        return df

    def transform(self, X):
        df = self._transform_tabela(X)
        df_clip = self._apply_clip(df)
        return self.ct_.transform(df_clip)

    def get_feature_names_out(self, input_features=None):
        return np.array(self.feature_names_out_)


class SeletorMascara(BaseEstimator, TransformerMixin):
    \"\"\"Seleciona colunas conforme mascara binaria (usado pelo Algoritmo Genetico dentro do Pipeline).\"\"\"

    def __init__(self, mascara=None):
        self.mascara = mascara

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        if self.mascara is None:
            return X
        m = np.asarray(self.mascara, dtype=bool)
        return X[:, m]


def criar_pipeline(estimador, usar_engenharia=True, reducao=None):
    passos = [("prep", PreprocessadorADA(usar_engenharia=usar_engenharia))]
    if reducao is not None:
        passos.append(("red", reducao))
    passos.append(("clf", estimador))
    return Pipeline(passos)


def avaliar_cv(pipe, X, y, groups, cv_obj):
    f1s, bals, aucs, tempos = [], [], [], []
    for tr_i, va_i in cv_obj.split(X, y, groups):
        p = clone(pipe)
        t0 = time.perf_counter()
        p.fit(X.iloc[tr_i], y.iloc[tr_i])
        tempos.append(time.perf_counter() - t0)
        pred = p.predict(X.iloc[va_i])
        f1s.append(f1_score(y.iloc[va_i], pred, average="macro", zero_division=0))
        bals.append(balanced_accuracy_score(y.iloc[va_i], pred))
        if hasattr(p, "predict_proba"):
            proba = p.predict_proba(X.iloc[va_i])
            cls_ordem = list(p.classes_)
            # Reordenar colunas conforme CLASSES_INT se necessario
            idx_ord = [cls_ordem.index(c) for c in CLASSES_INT]
            y_bin = pd.get_dummies(y.iloc[va_i]).reindex(columns=CLASSES_INT, fill_value=0).values
            aucs.append(roc_auc_score(y_bin, proba[:, idx_ord], multi_class="ovr", average="macro"))
        else:
            aucs.append(np.nan)
    return {
        "f1_cv_media": float(np.mean(f1s)),
        "f1_cv_dp": float(np.std(f1s, ddof=1)),
        "bal_acc_cv_media": float(np.mean(bals)),
        "roc_auc_cv_media": float(np.nanmean(aucs)),
        "tempo_fold_s": float(np.mean(tempos)),
    }


# Verificar dimensao gerada pelo PreprocessadorADA no treino
_prep_check = PreprocessadorADA(usar_engenharia=True).fit(X_tr, y_tr)
_prep_sem = PreprocessadorADA(usar_engenharia=False).fit(X_tr, y_tr)
print(f"Atributos apos pre-processamento (SEM engenharia): {len(_prep_sem.feature_names_out_)}")
print(f"Atributos apos pre-processamento (COM engenharia): {len(_prep_check.feature_names_out_)}")

# --- Medicao do efeito da engenharia de atributos nos 3 modelos padrao ---
MODELOS_PADRAO = {
    "LogisticRegression": LogisticRegression(max_iter=2000, random_state=SEED),
    "RandomForest": RandomForestClassifier(random_state=SEED, n_jobs=N_JOBS),
    "MLP": MLPClassifier(max_iter=300, early_stopping=True, random_state=SEED),
}

if RODAR_BUSCAS:
    linhas_eng = []
    for nome, est in MODELOS_PADRAO.items():
        for flag, rotulo in [(False, "Sem novos atributos"), (True, "Com novos atributos")]:
            res = avaliar_cv(criar_pipeline(clone(est), usar_engenharia=flag), X_tr, y_tr, g_tr, cv)
            linhas_eng.append({"modelo": nome, "versao": rotulo, **res})
    df_eng = pd.DataFrame(linhas_eng)
    df_eng.to_csv(caminho_csv("efeito_atributos.csv"), index=False)
else:
    df_eng = ler_csv("efeito_atributos.csv")

print("\\nEfeito da engenharia de atributos (CV 5 dobras por dia, modelos padrao):")
display(df_eng[["modelo", "versao", "f1_cv_media", "f1_cv_dp", "bal_acc_cv_media", "roc_auc_cv_media"]].round(4))

# Decisao guiada por CV: usar engenharia se melhorar a media geral ou maioria dos modelos
ganho_medio = (
    df_eng[df_eng["versao"] == "Com novos atributos"]["f1_cv_media"].mean()
    - df_eng[df_eng["versao"] == "Sem novos atributos"]["f1_cv_media"].mean()
)
USAR_ENGENHARIA = bool(ganho_medio >= -0.002)
print(f"Delta medio de F1-macro com novos atributos: {ganho_medio:+.4f} -> USAR_ENGENHARIA={USAR_ENGENHARIA}")
"""
    )

    # ------------------------------------------------------------------
    # 6. BASELINE E MODELOS PADRAO
    # ------------------------------------------------------------------
    md(
        """
## 6. Baseline e modelos padrao ("antes" do ajuste)

Avaliamos na validacao cruzada de 5 partes o baseline obrigatorio (`DummyClassifier`, classe mais frequente) e os tres modelos supervisionados com parametros padrao do scikit-learn: `LogisticRegression`, `RandomForestClassifier` e `MLPClassifier`.
"""
    )

    code(
        """
if RODAR_BUSCAS:
    linhas_base = []
    # Baseline obrigatorio
    res_dummy = avaliar_cv(criar_pipeline(DummyClassifier(strategy="most_frequent"), usar_engenharia=USAR_ENGENHARIA), X_tr, y_tr, g_tr, cv)
    linhas_base.append({"modelo": "Baseline", "versao": "padrao", **res_dummy})
    for nome, est in MODELOS_PADRAO.items():
        res = avaliar_cv(criar_pipeline(clone(est), usar_engenharia=USAR_ENGENHARIA), X_tr, y_tr, g_tr, cv)
        linhas_base.append({"modelo": nome, "versao": "padrao", **res})
    df_padrao = pd.DataFrame(linhas_base)
    df_padrao.to_csv(caminho_csv("cv_padrao.csv"), index=False)
else:
    df_padrao = ler_csv("cv_padrao.csv")

display(df_padrao.round(4))
"""
    )

    # ------------------------------------------------------------------
    # 7. AJUSTE DE HIPERPARAMETROS
    # ------------------------------------------------------------------
    md(
        """
## 7. Ajuste de hiperparametros

Utilizamos uma **funcao unica `buscar()`** sobre o `Pipeline` inteiro (garantindo que winsorizacao, imputacao e escala sejam refeitos em cada dobra da CV), otimizando `scoring="f1_macro"`:
- **`LogisticRegression` (`GridSearchCV`):** grade exaustiva sobre `C` em escala logaritmica (`1e-3` a `1e2`), penalidade (`l1`, `l2`) e `class_weight` (`None`, `balanced`), com solver `saga`.
- **`RandomForestClassifier` (`RandomizedSearchCV`, 30 combinacoes):** busca sobre `n_estimators`, `max_features`, `min_samples_leaf`, `max_depth` e `class_weight`.
- **`MLPClassifier` (`RandomizedSearchCV`, 30 combinacoes):** busca sobre arquitetura (`hidden_layer_sizes`), regularizacao L2 (`alpha`), taxa de aprendizado (`learning_rate_init`), ativacao (`relu`, `tanh`) e `batch_size`, com `early_stopping=True`.

Registramos a grade, numero de combinacoes, tempo de busca, melhores hiperparametros, verificacao de borda e a curva de validacao do hiperparametro de maior efeito (Figura F5).
"""
    )

    code(
        """
def buscar(nome, estimador, grade, tipo="grid", n_iter=30):
    pipe = criar_pipeline(estimador, usar_engenharia=USAR_ENGENHARIA)
    if tipo == "grid":
        search = GridSearchCV(
            pipe, param_grid=grade, scoring="f1_macro", cv=cv,
            n_jobs=N_JOBS, refit=True, return_train_score=True
        )
    else:
        search = RandomizedSearchCV(
            pipe, param_distributions=grade, n_iter=n_iter, scoring="f1_macro",
            cv=cv, n_jobs=N_JOBS, random_state=SEED, refit=True, return_train_score=True
        )
    t0 = time.perf_counter()
    search.fit(X_tr, y_tr, groups=g_tr)
    duracao = time.perf_counter() - t0
    best_idx = search.best_index_
    cv_res = search.cv_results_
    f1_folds = [cv_res[f"split{k}_test_score"][best_idx] for k in range(5)]
    return {
        "modelo": nome,
        "ferramenta": "GridSearchCV" if tipo == "grid" else f"RandomizedSearchCV (n_iter={n_iter})",
        "n_combinacoes": len(cv_res["params"]),
        "tempo_busca_s": duracao,
        "f1_cv_media": float(np.mean(f1_folds)),
        "f1_cv_dp": float(np.std(f1_folds, ddof=1)),
        "melhores_params": search.best_params_,
        "search_obj": search,
    }


GRADES = {
    "LogisticRegression": (
        LogisticRegression(solver="saga", max_iter=2500, tol=1e-3, random_state=SEED),
        {
            "clf__C": [1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0],
            "clf__penalty": ["l1", "l2"],
            "clf__class_weight": [None, "balanced"],
        },
        "grid",
        None,
        "C em [1e-3..100] (11 pts log), penalty in {l1,l2}, class_weight in {None,balanced}",
    ),
    "RandomForest": (
        RandomForestClassifier(random_state=SEED, n_jobs=1),
        {
            "clf__n_estimators": [200, 400, 600, 800],
            "clf__max_features": ["sqrt", 0.2, 0.35, 0.5],
            "clf__min_samples_leaf": [2, 5, 10, 20, 35, 50],
            "clf__max_depth": [None, 6, 10, 14],
            "clf__class_weight": [None, "balanced", "balanced_subsample"],
        },
        "random",
        30,
        "n_estimators {200..800}, max_features {sqrt,0.2,0.35,0.5}, min_samples_leaf {2..50}, max_depth {None,6,10,14}, class_weight",
    ),
    "MLP": (
        MLPClassifier(max_iter=300, early_stopping=True, n_iter_no_change=15, random_state=SEED),
        {
            "clf__hidden_layer_sizes": [(32,), (64,), (64, 32), (64, 64), (128, 64)],
            "clf__alpha": loguniform(1e-5, 1e-1),
            "clf__learning_rate_init": loguniform(1e-4, 1e-2),
            "clf__activation": ["relu", "tanh"],
            "clf__batch_size": [32, 64, 128],
        },
        "random",
        30,
        "hidden_layer_sizes {(32,)..(128,64)}, alpha log[1e-5..1e-1], lr log[1e-4..1e-2], activation {relu,tanh}, batch {32,64,128}",
    ),
}

if RODAR_BUSCAS:
    res_buscas = []
    linhas_t2 = []
    for nome in MODELOS:
        est, grade, tipo, n_it, desc_grade = GRADES[nome]
        print(f"Executando busca para {nome} ({tipo})...")
        r = buscar(nome, est, grade, tipo=tipo, n_iter=n_it or 30)
        res_buscas.append(r)
        # Checagem de bordas simples
        borda_notas = []
        bp = r["melhores_params"]
        if nome == "LogisticRegression" and bp["clf__C"] in (1e-3, 100.0):
            borda_notas.append(f"C={bp['clf__C']} na borda")
        if nome == "RandomForest" and bp["clf__min_samples_leaf"] in (2, 50):
            borda_notas.append(f"min_samples_leaf={bp['clf__min_samples_leaf']} na borda")
        if nome == "MLP" and (bp["clf__alpha"] < 3e-5 or bp["clf__alpha"] > 3e-2):
            borda_notas.append(f"alpha={bp['clf__alpha']:.2e} proximo da borda")

        linhas_t2.append({
            "modelo": nome,
            "ferramenta": r["ferramenta"],
            "grade_resumo": desc_grade,
            "n_combinacoes": r["n_combinacoes"],
            "tempo_busca_s": round(r["tempo_busca_s"], 2),
            "f1_cv_media": r["f1_cv_media"],
            "f1_cv_dp": r["f1_cv_dp"],
            "melhores_params": json.dumps({k: (float(v) if isinstance(v, np.floating) else (int(v) if isinstance(v, np.integer) else v)) for k, v in bp.items()}),
            "alerta_borda": "; ".join(borda_notas) if borda_notas else "Nenhuma",
        })
        print(f"  -> {nome}: F1-macro CV = {r['f1_cv_media']:.4f} +/- {r['f1_cv_dp']:.4f} ({r['tempo_busca_s']:.1f}s) | {bp}")

    df_melhores = pd.DataFrame(linhas_t2)
    df_melhores.to_csv(caminho_csv("melhores_hiperparametros.csv"), index=False)

    # Curva de sensibilidade (Figura F5): parametro C na Regressao Logistica ajustada
    bp_lr = json.loads(df_melhores.loc[df_melhores["modelo"] == "LogisticRegression", "melhores_params"].iloc[0])
    c_vals = np.logspace(-3, 2, 11)
    pipe_vc = criar_pipeline(
        LogisticRegression(
            solver="saga", max_iter=2500, tol=1e-3, random_state=SEED,
            penalty=bp_lr["clf__penalty"], class_weight=bp_lr["clf__class_weight"]
        ),
        usar_engenharia=USAR_ENGENHARIA,
    )
    tr_scores, va_scores = validation_curve(
        pipe_vc, X_tr, y_tr, param_name="clf__C", param_range=c_vals,
        cv=cv, groups=g_tr, scoring="f1_macro", n_jobs=N_JOBS
    )
    df_curva_val = pd.DataFrame({
        "C": c_vals,
        "treino_media": tr_scores.mean(axis=1),
        "treino_dp": tr_scores.std(axis=1, ddof=1),
        "val_media": va_scores.mean(axis=1),
        "val_dp": va_scores.std(axis=1, ddof=1),
    })
    df_curva_val.to_csv(caminho_csv("curva_validacao.csv"), index=False)
else:
    df_melhores = ler_csv("melhores_hiperparametros.csv")
    df_curva_val = ler_csv("curva_validacao.csv")

display(df_melhores[["modelo", "ferramenta", "n_combinacoes", "tempo_busca_s", "f1_cv_media", "f1_cv_dp", "alerta_borda"]])


def construir_estimador_ajustado(nome):
    bp_raw = json.loads(df_melhores.loc[df_melhores["modelo"] == nome, "melhores_params"].iloc[0])
    params = {k.replace("clf__", ""): (tuple(v) if isinstance(v, list) else v) for k, v in bp_raw.items()}
    if nome == "LogisticRegression":
        return LogisticRegression(solver="saga", max_iter=2500, tol=1e-3, random_state=SEED, **params)
    if nome == "RandomForest":
        return RandomForestClassifier(random_state=SEED, n_jobs=N_JOBS, **params)
    if nome == "MLP":
        return MLPClassifier(max_iter=300, early_stopping=True, n_iter_no_change=15, random_state=SEED, **params)
    raise ValueError(nome)
"""
    )

    # ------------------------------------------------------------------
    # 8. REDUCAO DE DIMENSIONALIDADE (PCA + ALGORITMO GENETICO)
    # ------------------------------------------------------------------
    md(
        """
## 8. Reducao de dimensionalidade: PCA e Algoritmo Genetico (P1 Trilha B)

Comparamos duas familias distintas de reducao sobre os tres modelos ajustados:
1. **PCA (obrigatorio no P2):** `PCA(n_components=0.95)` e `PCA(n_components=K_MENOR)` (numero menor escolhido pela curva de variancia acumulada no treino, em torno de 80% de variancia).
2. **Algoritmo Genetico de selecao de atributos (Trilha B do Projeto 1):** cromossomo binário (1 = atributo mantido), funcao de custo `0,99 * (1 - F1_macro_CV) + 0,01 * (k / L)` avaliada exclusivamente no treino (CV 5-fold por dia com `LogisticRegression` rapida `lbfgs`), populacao 50, orcamento 5.000 avaliacoes (100 geracoes), torneio `k = 3`, cruzamento uniforme `0,9`, mutacao bit-flip `1/L`, elitismo `2` e cache de avaliacoes.

Ao contrario do PCA (que gera combinacoes lineares opacas), o Algoritmo Genetico preserva os indicadores originais, respondendo diretamente a necessidade operacional de triagem do painel de monitoramento.
"""
    )

    code(
        """
# Ajuste do pre-processador e PCA no treino para curva de variancia explicada (F6) e projecao 2D (F7)
prep_tr = PreprocessadorADA(usar_engenharia=USAR_ENGENHARIA).fit(X_tr, y_tr)
Z_tr = prep_tr.transform(X_tr)
nomes_atributos_tr = list(prep_tr.feature_names_out_)
n_atributos_total = Z_tr.shape[1]

pca_full = PCA(random_state=SEED).fit(Z_tr)
var_acum = np.cumsum(pca_full.explained_variance_ratio_)
k_95 = int(np.searchsorted(var_acum, 0.95) + 1)
k_menor = int(np.searchsorted(var_acum, 0.80) + 1)
print(f"Total de atributos pos-preprocessamento: {n_atributos_total}")
print(f"PCA 95% variancia: {k_95} componentes | PCA 80% (cotovelo): {k_menor} componentes")


def executar_ag_selecao(Z_matriz, y_series, groups_arr, cv_obj, n_pop=50, n_geracoes=100, seed=SEED):
    \"\"\"Algoritmo Genetico binario (protocolo baseline Trilha B do Projeto 1) com cache.\"\"\"
    rng = np.random.default_rng(seed)
    L = Z_matriz.shape[1]
    y_arr = y_series.values
    splits = list(cv_obj.split(Z_matriz, y_arr, groups_arr))
    cache = {}

    def avaliar_cromossomo_sem_cache(bits_tuple):
        mask = np.fromiter(bits_tuple, dtype=bool, count=L)
        k_used = int(mask.sum())
        if k_used == 0:
            return 1.0, 0.0, 0
        Z_sub = Z_matriz[:, mask]
        f1s = []
        for tr_i, va_i in splits:
            clf = LogisticRegression(C=0.1, max_iter=400, class_weight="balanced", random_state=seed)
            clf.fit(Z_sub[tr_i], y_arr[tr_i])
            pred = clf.predict(Z_sub[va_i])
            f1s.append(f1_score(y_arr[va_i], pred, average="macro", zero_division=0))
        f1_m = float(np.mean(f1s))
        custo = 0.99 * (1.0 - f1_m) + 0.01 * (k_used / L)
        return float(custo), f1_m, k_used

    # Populacao inicial aleatoria (p = 0.5)
    pop = (rng.random((n_pop, L)) < 0.5).astype(np.int8)
    historico = []
    avaliacoes = 0
    t0 = time.perf_counter()

    def avaliar_pop(populacao):
        nonlocal avaliacoes
        chaves = [tuple(int(b) for b in ind) for ind in populacao]
        novas = list({k for k in chaves if k not in cache})
        if novas:
            resultados_novos = Parallel(n_jobs=N_JOBS)(
                delayed(avaliar_cromossomo_sem_cache)(k) for k in novas
            )
            for k, res in zip(novas, resultados_novos):
                cache[k] = res
        avaliacoes += len(populacao)
        return [cache[k] for k in chaves]

    def torneio(custos, k=3):
        candidatos = rng.integers(0, len(custos), size=k)
        return candidatos[int(np.argmin(custos[candidatos]))]

    fitness_list = avaliar_pop(pop)
    custos = np.array([f[0] for f in fitness_list])
    best_idx = int(np.argmin(custos))
    best_chrom = pop[best_idx].copy()
    best_tuple = fitness_list[best_idx]

    historico.append({
        "geracao": 0, "avaliacoes": avaliacoes,
        "melhor_custo": best_tuple[0], "melhor_f1_cv": best_tuple[1],
        "n_atributos": best_tuple[2], "custo_medio_pop": float(np.mean(custos)),
    })

    for ger in range(1, n_geracoes + 1):
        ordem = np.argsort(custos)
        nova_pop = [pop[ordem[0]].copy(), pop[ordem[1]].copy()]  # Elitismo = 2
        while len(nova_pop) < n_pop:
            p1 = pop[torneio(custos, k=3)]
            p2 = pop[torneio(custos, k=3)]
            if rng.random() < 0.9:
                # Cruzamento uniforme
                mask_cx = rng.random(L) < 0.5
                f1_ind = np.where(mask_cx, p1, p2)
                f2_ind = np.where(mask_cx, p2, p1)
            else:
                f1_ind, f2_ind = p1.copy(), p2.copy()

            # Mutacao bit-flip por gene com probabilidade 1/L
            mut1 = rng.random(L) < (1.0 / L)
            mut2 = rng.random(L) < (1.0 / L)
            f1_ind = np.bitwise_xor(f1_ind, mut1.astype(np.int8))
            f2_ind = np.bitwise_xor(f2_ind, mut2.astype(np.int8))

            nova_pop.append(f1_ind)
            if len(nova_pop) < n_pop:
                nova_pop.append(f2_ind)

        pop = np.array(nova_pop, dtype=np.int8)
        fitness_list = avaliar_pop(pop)
        custos = np.array([f[0] for f in fitness_list])
        g_best = int(np.argmin(custos))
        if custos[g_best] < best_tuple[0]:
            best_chrom = pop[g_best].copy()
            best_tuple = fitness_list[g_best]

        historico.append({
            "geracao": ger, "avaliacoes": avaliacoes,
            "melhor_custo": best_tuple[0], "melhor_f1_cv": best_tuple[1],
            "n_atributos": best_tuple[2], "custo_medio_pop": float(np.mean(custos)),
        })

    tempo_ag = time.perf_counter() - t0
    print(f"AG concluido em {tempo_ag:.1f}s | {avaliacoes} avaliacoes ({len(cache)} unicas) | Melhor F1 CV={best_tuple[1]:.4f} com {best_tuple[2]}/{L} atributos")
    return best_chrom.astype(bool), pd.DataFrame(historico), tempo_ag


if RODAR_BUSCAS:
    # 1. Executar Algoritmo Genetico completo (5.000 avaliacoes, protocolo P1) sobre todo o treino
    #    para curva de convergencia (F10), lista final de indicadores e ajuste final no teste
    print("Executando Algoritmo Genetico completo no treino (5.000 avaliacoes, protocolo P1)...")
    mascara_ag, df_ag_hist, tempo_ag_s = executar_ag_selecao(Z_tr, y_tr, g_tr, cv, n_pop=50, n_geracoes=100, seed=SEED)
    df_ag_hist.to_csv(caminho_csv("ag_convergencia.csv"), index=False)

    df_ag_cols = pd.DataFrame({
        "indice": range(n_atributos_total),
        "atributo": nomes_atributos_tr,
        "selecionado_ag": mascara_ag.astype(int),
    })
    df_ag_cols.to_csv(caminho_csv("ag_atributos_selecionados.csv"), index=False)
    atributos_ag_nomes = [n for n, m in zip(nomes_atributos_tr, mascara_ag) if m]

    # 2. Nested CV para o AG: para eliminar selection overfitting (vazamento interno na CV),
    #    rodamos uma mascara AG independente dentro do treino de cada dobra (CV interna de 3 dobras)
    print("Calculando mascaras AG aninhadas (Nested CV, 5 dobras sem vazamento de selecao)...")
    mascaras_ag_por_dobra = []
    cv_interna = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
    for fold_idx, (tr_i, va_i) in enumerate(cv.split(X_tr, y_tr, g_tr)):
        prep_f = PreprocessadorADA(usar_engenharia=USAR_ENGENHARIA).fit(X_tr.iloc[tr_i], y_tr.iloc[tr_i])
        Z_f_tr = prep_f.transform(X_tr.iloc[tr_i])
        m_fold, _, _ = executar_ag_selecao(
            Z_f_tr, y_tr.iloc[tr_i].reset_index(drop=True), g_tr[tr_i],
            cv_interna, n_pop=30, n_geracoes=30, seed=SEED + fold_idx
        )
        mascaras_ag_por_dobra.append((prep_f, m_fold))

    # 3. Comparar todos os 3 modelos ajustados em todas as reducoes na CV
    reducoes_cfg = [
        ("nenhum", None, n_atributos_total),
        ("pca_95", PCA(n_components=0.95, random_state=SEED), k_95),
        (f"pca_{k_menor}", PCA(n_components=k_menor, random_state=SEED), k_menor),
        ("ag_selecao", "AG_NESTED", int(np.round(np.mean([m.sum() for _, m in mascaras_ag_por_dobra])))),
    ]

    linhas_red = []
    for nome in MODELOS:
        for r_nome, r_obj, n_feat_ref in reducoes_cfg:
            est = construir_estimador_ajustado(nome)
            if r_obj == "AG_NESTED":
                f1s, bals, aucs, tempos = [], [], [], []
                for fold_idx, (tr_i, va_i) in enumerate(cv.split(X_tr, y_tr, g_tr)):
                    prep_f, m_fold = mascaras_ag_por_dobra[fold_idx]
                    Z_f_tr = prep_f.transform(X_tr.iloc[tr_i])[:, m_fold]
                    Z_f_va = prep_f.transform(X_tr.iloc[va_i])[:, m_fold]
                    clf_f = clone(est)
                    t0 = time.perf_counter()
                    clf_f.fit(Z_f_tr, y_tr.iloc[tr_i])
                    tempos.append(time.perf_counter() - t0)
                    pred = clf_f.predict(Z_f_va)
                    f1s.append(f1_score(y_tr.iloc[va_i], pred, average="macro", zero_division=0))
                    bals.append(balanced_accuracy_score(y_tr.iloc[va_i], pred))
                    proba = clf_f.predict_proba(Z_f_va)
                    cls_ord = list(clf_f.classes_)
                    idx_ord = [cls_ord.index(c) for c in CLASSES_INT]
                    y_bin = pd.get_dummies(y_tr.iloc[va_i]).reindex(columns=CLASSES_INT, fill_value=0).values
                    aucs.append(roc_auc_score(y_bin, proba[:, idx_ord], multi_class="ovr", average="macro"))
                res_r = {
                    "f1_cv_media": float(np.mean(f1s)),
                    "f1_cv_dp": float(np.std(f1s, ddof=1)),
                    "bal_acc_cv_media": float(np.mean(bals)),
                    "roc_auc_cv_media": float(np.nanmean(aucs)),
                    "tempo_fold_s": float(np.mean(tempos)),
                }
            else:
                res_r = avaliar_cv(criar_pipeline(est, usar_engenharia=USAR_ENGENHARIA, reducao=r_obj), X_tr, y_tr, g_tr, cv)

            linhas_red.append({
                "modelo": nome,
                "reducao": r_nome,
                "n_atributos": n_feat_ref,
                **res_r,
            })

    df_reducao = pd.DataFrame(linhas_red)
    df_reducao.to_csv(caminho_csv("cv_reducao.csv"), index=False)

    # Salvar curva de variancia do PCA para reproducao rapida
    pd.DataFrame({
        "n_componentes": np.arange(1, len(var_acum) + 1),
        "variancia_explicada": pca_full.explained_variance_ratio_,
        "variancia_acumulada": var_acum,
    }).to_csv(caminho_csv("pca_variancia.csv"), index=False)
else:
    df_ag_hist = ler_csv("ag_convergencia.csv")
    df_ag_cols = ler_csv("ag_atributos_selecionados.csv")
    df_reducao = ler_csv("cv_reducao.csv")
    atributos_ag_nomes = df_ag_cols.loc[df_ag_cols["selecionado_ag"] == 1, "atributo"].tolist()

print("\\nComparacao de reducoes de dimensionalidade na CV (5 dobras por dia):")
display(df_reducao.round(4))

# Escolher a melhor reducao REAL (excluindo 'nenhum') por modelo estritamente por CV para as linhas 8-10 da T1
MELHOR_REDUCAO_POR_MODELO = {}
for nome in MODELOS:
    sub = df_reducao[(df_reducao["modelo"] == nome) & (df_reducao["reducao"] != "nenhum")]
    melhor_row = sub.sort_values(["f1_cv_media", "n_atributos"], ascending=[False, True]).iloc[0]
    MELHOR_REDUCAO_POR_MODELO[nome] = melhor_row["reducao"]
    print(f"Melhor reducao CV para {nome:18s}: {melhor_row['reducao']} (F1 CV={melhor_row['f1_cv_media']:.4f}, {int(melhor_row['n_atributos'])} atributos)")

print(f"\\nAtributos selecionados pelo Algoritmo Genetico ({len(atributos_ag_nomes)}/{n_atributos_total}):")
print(atributos_ag_nomes[:20], "..." if len(atributos_ag_nomes) > 20 else "")
"""
    )

    # ------------------------------------------------------------------
    # 9. AVALIACAO FINAL NO TESTE + ANALISES COMPLEMENTARES
    # ------------------------------------------------------------------
    md(
        """
## 9. Avaliacao final no teste (uso unico) e analises complementares

1. **Selecao do modelo a entregar (estritamente por CV):** decidimos qual das 9 configuracoes candidatas (3 modelos x padrao, ajustado, ajustado+reducao) sera entregue **antes** de olhar qualquer metrica de teste, usando `assert` explicito.
2. **Avaliacao unica no conjunto de teste:** exatamente as **10 linhas da Tabela T1** (Baseline + 3 padrao + 3 ajustados sem reducao + 3 ajustados com a melhor reducao de CV).
3. **Analises complementares de uso real no mercado:** calibracao probabilistica (Brier score), precisao nas previsoes de alta confianca (simulacao do filtro de veto no Fazza), comparacao contra regras heuristicas simples, teste cronologico 80/20 (medicao de *drift*) e impacto do vazamento ao embaralhar snapshots sem grupos.
"""
    )

    code(
        """
# ------------------------------------------------------------------
# 9.1 ESCOLHA DO MODELO A ENTREGAR (ESTRITAMENTE POR CV)
# ------------------------------------------------------------------
candidatos_cv = []
for _, row in df_padrao[df_padrao["modelo"] != "Baseline"].iterrows():
    candidatos_cv.append({
        "modelo": row["modelo"], "versao": "padrao", "reducao": "nenhum",
        "n_atributos": n_atributos_total, "f1_cv_media": row["f1_cv_media"],
        "f1_cv_dp": row["f1_cv_dp"], "tempo_fold_s": row["tempo_fold_s"],
    })
for nome in MODELOS:
    sub_none = df_reducao[(df_reducao["modelo"] == nome) & (df_reducao["reducao"] == "nenhum")].iloc[0]
    candidatos_cv.append({
        "modelo": nome, "versao": "ajustado", "reducao": "nenhum",
        "n_atributos": int(sub_none["n_atributos"]), "f1_cv_media": sub_none["f1_cv_media"],
        "f1_cv_dp": sub_none["f1_cv_dp"], "tempo_fold_s": sub_none["tempo_fold_s"],
    })
    red_win = MELHOR_REDUCAO_POR_MODELO[nome]
    sub_red = df_reducao[(df_reducao["modelo"] == nome) & (df_reducao["reducao"] == red_win)].iloc[0]
    candidatos_cv.append({
        "modelo": nome, "versao": f"ajustado + {red_win}", "reducao": red_win,
        "n_atributos": int(sub_red["n_atributos"]), "f1_cv_media": sub_red["f1_cv_media"],
        "f1_cv_dp": sub_red["f1_cv_dp"], "tempo_fold_s": sub_red["tempo_fold_s"],
    })

df_cand_cv = pd.DataFrame(candidatos_cv)
assert not any("teste" in c for c in df_cand_cv.columns), "VAZAMENTO: coluna de teste detectada na selecao!"

# Criterio formal: maior F1-macro CV; empate tecnico (< 0,5 * dp do lider) desempatado por menos atributos e interpretabilidade
ordem_interp = {"LogisticRegression": 1, "RandomForest": 2, "MLP": 3}
df_cand_cv["rank_interp"] = df_cand_cv["modelo"].map(ordem_interp)
melhor_f1 = df_cand_cv["f1_cv_media"].max()
dp_lider = df_cand_cv.loc[df_cand_cv["f1_cv_media"].idxmax(), "f1_cv_dp"]
empates = df_cand_cv[df_cand_cv["f1_cv_media"] >= melhor_f1 - 0.5 * dp_lider].copy()
vencedor_cv = empates.sort_values(["f1_cv_media", "n_atributos", "rank_interp"], ascending=[False, True, True]).iloc[0]

MODELO_ESCOLHIDO = vencedor_cv["modelo"]
VERSAO_ESCOLHIDA = vencedor_cv["versao"]
REDUCAO_ESCOLHIDA = vencedor_cv["reducao"]

print(f"Lider bruto CV: F1={melhor_f1:.4f} (dp={dp_lider:.4f})")
print(f"Modelo escolhido exclusivamente por CV: {MODELO_ESCOLHIDO} ({VERSAO_ESCOLHIDA}) -> F1 CV={vencedor_cv['f1_cv_media']:.4f} +/- {vencedor_cv['f1_cv_dp']:.4f}")


def ajustar_e_prever_config(est, red_nome, X_fit, y_fit, X_eval):
    t0 = time.perf_counter()
    if red_nome == "ag_selecao":
        prep = PreprocessadorADA(usar_engenharia=USAR_ENGENHARIA).fit(X_fit, y_fit)
        cols = list(prep.feature_names_out_)
        idx_keep = [i for i, c in enumerate(cols) if c in atributos_ag_nomes]
        Z_fit = prep.transform(X_fit)[:, idx_keep]
        clf = clone(est).fit(Z_fit, y_fit)
        t_treino = time.perf_counter() - t0
        t1 = time.perf_counter()
        Z_eval = prep.transform(X_eval)[:, idx_keep]
        pred = clf.predict(Z_eval)
        proba = clf.predict_proba(Z_eval)
        t_prev = (time.perf_counter() - t1) * 1000.0
        n_feat = len(idx_keep)
        cls_ord = list(clf.classes_)
        modelo_obj = (prep, idx_keep, clf)
    else:
        red_obj = None
        if red_nome == "pca_95":
            red_obj = PCA(n_components=0.95, random_state=SEED)
        elif red_nome.startswith("pca_"):
            red_obj = PCA(n_components=int(red_nome.split("_")[1]), random_state=SEED)
        pipe = criar_pipeline(clone(est), usar_engenharia=USAR_ENGENHARIA, reducao=red_obj)
        pipe.fit(X_fit, y_fit)
        t_treino = time.perf_counter() - t0
        t1 = time.perf_counter()
        pred = pipe.predict(X_eval)
        proba = pipe.predict_proba(X_eval)
        t_prev = (time.perf_counter() - t1) * 1000.0
        if red_obj is not None:
            n_feat = int(pipe.named_steps["red"].n_components_)
        else:
            n_feat = int(len(pipe.named_steps["prep"].feature_names_out_))
        cls_ord = list(pipe.classes_)
        modelo_obj = pipe

    # Alinhar colunas de probabilidade a ordem CLASSES_INT = [0, 1, 2]
    proba_alinhada = np.zeros((len(X_eval), len(CLASSES_INT)))
    for j, c in enumerate(CLASSES_INT):
        if c in cls_ord:
            proba_alinhada[:, j] = proba[:, cls_ord.index(c)]
    return pred, proba_alinhada, n_feat, t_treino, t_prev, modelo_obj


def calcular_metricas_teste(y_true, pred, proba_alinhada):
    y_bin = pd.get_dummies(y_true).reindex(columns=CLASSES_INT, fill_value=0).values
    try:
        auc = float(roc_auc_score(y_bin, proba_alinhada, multi_class="ovr", average="macro"))
    except Exception:
        auc = np.nan
    brier_mc = float(np.mean(np.sum((proba_alinhada - y_bin) ** 2, axis=1)))
    return {
        "f1_macro_teste": float(f1_score(y_true, pred, average="macro", zero_division=0)),
        "acuracia_teste": float(accuracy_score(y_true, pred)),
        "bal_acc_teste": float(balanced_accuracy_score(y_true, pred)),
        "precisao_macro_teste": float(precision_score(y_true, pred, average="macro", zero_division=0)),
        "recall_macro_teste": float(recall_score(y_true, pred, average="macro", zero_division=0)),
        "roc_auc_teste": auc,
        "brier_teste": brier_mc,
    }


# ------------------------------------------------------------------
# 9.2 LEITURA UNICA DO CONJUNTO DE TESTE (EXATAMENTE AS 10 LINHAS DA T1)
# ------------------------------------------------------------------
if RODAR_BUSCAS:
    X_te, y_te = _X_te_reservado, _y_te_reservado
    configs_t1 = [("Baseline", "padrao", "nenhum", DummyClassifier(strategy="most_frequent"))]
    for nome in MODELOS:
        configs_t1.append((nome, "padrao", "nenhum", clone(MODELOS_PADRAO[nome])))
    for nome in MODELOS:
        configs_t1.append((nome, "ajustado", "nenhum", construir_estimador_ajustado(nome)))
    for nome in MODELOS:
        red_w = MELHOR_REDUCAO_POR_MODELO[nome]
        configs_t1.append((nome, f"ajustado + {red_w}", red_w, construir_estimador_ajustado(nome)))

    assert len(configs_t1) == 10, "A Tabela T1 deve conter exatamente 10 configuracoes!"

    linhas_t1 = []
    pred_vencedor, proba_vencedor, obj_vencedor = None, None, None
    for nome, versao, red_nome, est in configs_t1:
        pred, proba, n_feat, t_tr, t_pr, m_obj = ajustar_e_prever_config(est, red_nome, X_tr, y_tr, X_te)
        m_te = calcular_metricas_teste(y_te, pred, proba)

        # Recuperar CV correspondente
        if nome == "Baseline":
            cv_row = df_padrao[df_padrao["modelo"] == "Baseline"].iloc[0]
        elif versao == "padrao":
            cv_row = df_padrao[df_padrao["modelo"] == nome].iloc[0]
        else:
            cv_row = df_reducao[(df_reducao["modelo"] == nome) & (df_reducao["reducao"] == red_nome)].iloc[0]

        linhas_t1.append({
            "modelo": nome,
            "versao": versao,
            "reducao": red_nome,
            "n_atributos": n_feat,
            "f1_cv_media": float(cv_row["f1_cv_media"]),
            "f1_cv_dp": float(cv_row["f1_cv_dp"]),
            **m_te,
            "tempo_treino_s": round(t_tr, 3),
            "tempo_prev_ms": round(t_pr, 2),
        })
        if nome == MODELO_ESCOLHIDO and versao == VERSAO_ESCOLHIDA:
            pred_vencedor, proba_vencedor, obj_vencedor = pred, proba, m_obj

    df_t1 = pd.DataFrame(linhas_t1)
    df_t1.to_csv(caminho_csv("resultados_configuracoes.csv"), index=False)
    df_t1.to_csv(caminho_csv("T1.csv"), index=False)
    df_melhores.to_csv(caminho_csv("T2.csv"), index=False)

    # Salvar predicoes e metricas por classe do modelo vencedor
    df_pred_te = pd.DataFrame({
        "y_real": pd.Series(y_te.values).map(MAPA_INV).values,
        "y_pred": pd.Series(pred_vencedor).map(MAPA_INV).values,
        "prob_Baixa": proba_vencedor[:, 0],
        "prob_Neutro": proba_vencedor[:, 1],
        "prob_Alta": proba_vencedor[:, 2],
        "confianca_max": proba_vencedor.max(axis=1),
    })
    df_pred_te.to_csv(caminho_csv("predicoes_teste.csv"), index=False)

    rep_dict = classification_report(y_te, pred_vencedor, labels=CLASSES_INT, target_names=CLASSES, output_dict=True, zero_division=0)
    df_por_classe = pd.DataFrame({c: rep_dict[c] for c in CLASSES}).T.reset_index().rename(columns={"index": "classe"})
    df_por_classe.to_csv(caminho_csv("metricas_por_classe.csv"), index=False)

    # ------------------------------------------------------------------
    # 9.3 ANALISES COMPLEMENTARES (NAO ALTERAM A ESCOLHA DO MODELO)
    # ------------------------------------------------------------------
    # A) Regras heuristicas simples no teste (referencia pratica de trade)
    regra_rsi = np.where(X_te["rsi_1h"] < 35, 2, np.where(X_te["rsi_1h"] > 65, 0, 1))
    regra_cvd = np.where(X_te["cvd_dominante"] == "COMPRADORES", 2, np.where(X_te["cvd_dominante"] == "VENDEDORES", 0, 1))
    # B) Filtro operacional por faixa de confianca (top 20% e top 40% das previsoes mais confiantes)
    q80 = np.quantile(df_pred_te["confianca_max"], 0.80)
    q60 = np.quantile(df_pred_te["confianca_max"], 0.60)
    mask_top20 = df_pred_te["confianca_max"] >= q80
    mask_top40 = df_pred_te["confianca_max"] >= q60
    df_uso_pratico = pd.DataFrame([
        {"cenario": "Modelo vencedor (100% do teste)", "cobertura_pct": 100.0,
          "acuracia": accuracy_score(y_te, pred_vencedor),
          "f1_macro": f1_score(y_te, pred_vencedor, average="macro", zero_division=0)},
        {"cenario": "Filtro confianca Top 40% (p >= p60)", "cobertura_pct": float(mask_top40.mean() * 100),
          "acuracia": accuracy_score(y_te[mask_top40], pred_vencedor[mask_top40]),
          "f1_macro": f1_score(y_te[mask_top40], pred_vencedor[mask_top40], average="macro", zero_division=0)},
        {"cenario": "Filtro confianca Top 20% (p >= p80)", "cobertura_pct": float(mask_top20.mean() * 100),
          "acuracia": accuracy_score(y_te[mask_top20], pred_vencedor[mask_top20]),
          "f1_macro": f1_score(y_te[mask_top20], pred_vencedor[mask_top20], average="macro", zero_division=0)},
        {"cenario": "Regra simples: RSI 1h (<35 Alta / >65 Baixa)", "cobertura_pct": 100.0,
          "acuracia": accuracy_score(y_te, regra_rsi),
          "f1_macro": f1_score(y_te, regra_rsi, average="macro", zero_division=0)},
        {"cenario": "Regra simples: CVD dominante", "cobertura_pct": 100.0,
          "acuracia": accuracy_score(y_te, regra_cvd),
          "f1_macro": f1_score(y_te, regra_cvd, average="macro", zero_division=0)},
    ])
    df_uso_pratico.to_csv(caminho_csv("analise_uso_pratico.csv"), index=False)

    # C) Analise de vazamento e drift temporal (somente no treino para CV; mais split cronologico 80/20 no dataset)
    est_win = construir_estimador_ajustado(MODELO_ESCOLHIDO)
    cv_naive = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    f1s_naive = []
    for tr_i, va_i in cv_naive.split(X_tr, y_tr):
        p_n = criar_pipeline(clone(est_win), usar_engenharia=USAR_ENGENHARIA)
        p_n.fit(X_tr.iloc[tr_i], y_tr.iloc[tr_i])
        f1s_naive.append(f1_score(y_tr.iloc[va_i], p_n.predict(X_tr.iloc[va_i]), average="macro", zero_division=0))

    # Split estritamente cronologico (primeiros 80% passado -> embargo 2h -> ultimos 20% futuro)
    corte_crono = int(len(df_raw) * 0.80)
    t_corte = df_raw["timestamp_dt"].iloc[corte_crono]
    df_crono_tr = df_raw[df_raw["timestamp_dt"] <= t_corte - pd.Timedelta(hours=2)]
    df_crono_te = df_raw[df_raw["timestamp_dt"] >= t_corte]
    X_c_tr = df_crono_tr.drop(columns=["target_2h", "timestamp_dt"])
    y_c_tr = df_crono_tr["target_2h"].map(MAPA_CLASSE).astype(int)
    X_c_te = df_crono_te.drop(columns=["target_2h", "timestamp_dt"])
    y_c_te = df_crono_te["target_2h"].map(MAPA_CLASSE).astype(int)
    pred_c, proba_c, _, _, _, _ = ajustar_e_prever_config(est_win, REDUCAO_ESCOLHIDA, X_c_tr, y_c_tr, X_c_te)
    f1_crono = float(f1_score(y_c_te, pred_c, average="macro", zero_division=0))
    acc_crono = float(accuracy_score(y_c_te, pred_c))

    df_temporal = pd.DataFrame([
        {"esquema": "CV StratifiedKFold embaralhada (COM vazamento temporal)", "f1_macro": float(np.mean(f1s_naive)), "dp": float(np.std(f1s_naive, ddof=1)), "obs": "Inflada por vizinhos de 30 min"},
        {"esquema": "CV StratifiedGroupKFold por dia (SEM vazamento)", "f1_macro": float(vencedor_cv["f1_cv_media"]), "dp": float(vencedor_cv["f1_cv_dp"]), "obs": "Protocolo oficial do projeto"},
        {"esquema": "Split estritamente cronologico 80/20 (futuro puro)", "f1_macro": f1_crono, "dp": np.nan, "obs": f"Acuracia={acc_crono:.3f} nos ultimos 20% do tempo"},
    ])
    df_temporal.to_csv(caminho_csv("analise_temporal.csv"), index=False)

    # D) Importancia de variaveis (Random Forest ajustada no treino) para triagem do painel
    pipe_rf_imp = criar_pipeline(construir_estimador_ajustado("RandomForest"), usar_engenharia=USAR_ENGENHARIA).fit(X_tr, y_tr)
    nomes_imp = list(pipe_rf_imp.named_steps["prep"].feature_names_out_)
    imps = pipe_rf_imp.named_steps["clf"].feature_importances_
    df_imp = pd.DataFrame({"atributo": nomes_imp, "importancia_rf": imps}).sort_values("importancia_rf", ascending=False)
    df_imp.to_csv(caminho_csv("importancia_atributos.csv"), index=False)
else:
    # Modo rapido (RODAR_BUSCAS = False): reajusta os tres modelos finais no treino e carrega CSVs publicos
    t0_re = time.perf_counter()
    for nome_m in MODELOS:
        est_m = construir_estimador_ajustado(nome_m)
        _ = criar_pipeline(clone(est_m), usar_engenharia=USAR_ENGENHARIA).fit(X_tr, y_tr)
    print(f"Tres modelos finais ({', '.join(MODELOS)}) reajustados no treino em {time.perf_counter() - t0_re:.2f}s (modo rapido).")
    df_t1 = ler_csv("resultados_configuracoes.csv")
    df_pred_te = ler_csv("predicoes_teste.csv")
    df_por_classe = ler_csv("metricas_por_classe.csv")
    df_uso_pratico = ler_csv("analise_uso_pratico.csv")
    df_temporal = ler_csv("analise_temporal.csv")
    df_imp = ler_csv("importancia_atributos.csv")

print("\\n=== TABELA T1 — AVALIACAO FINAL NO TESTE (10 CONFIGURACOES) ===")
cols_t1_show = [
    "modelo", "versao", "n_atributos", "f1_cv_media", "f1_cv_dp",
    "f1_macro_teste", "acuracia_teste", "bal_acc_teste",
    "precisao_macro_teste", "recall_macro_teste", "roc_auc_teste",
    "brier_teste", "tempo_treino_s", "tempo_prev_ms"
]
display(df_t1[cols_t1_show].round(4))

print("\\n=== METRICAS POR CLASSE DO MODELO ESCOLHIDO ===")
display(df_por_classe.round(4))

print("\\n=== ANALISE COMPLEMENTAR: USO PRATICO (FILTRO DE CONFIANCA vs REGRAS SIMPLES) ===")
display(df_uso_pratico.round(4))

print("\\n=== ANALISE COMPLEMENTAR: VAZAMENTO TEMPORAL E DRIFT ===")
display(df_temporal.round(4))

print("\\n=== TOP 15 INDICADORES MAIS IMPORTANTES (RANDOM FOREST NO TREINO) ===")
display(df_imp.head(15).round(4))
"""
    )

    # ------------------------------------------------------------------
    # 10. FIGURAS E TABELAS OBRIGATORIAS (F3 A F9 + COMPLEMENTARES)
    # ------------------------------------------------------------------
    md(
        """
## 10. Figuras obrigatorias (F3 a F9) e figuras complementares

Todas as figuras seguem as regras da Secao 10 do edital: fonte minima de `16 pt`, paleta acessivel a daltonicos, cores fixas por modelo, baseline destacado em preto tracejado, barras de erro com desvio padrao (`ddof=1`) e comparacao nos mesmos eixos.
"""
    )

    code(
        """
# --- F3. Diagrama do pipeline ---
fig, ax = plt.subplots(figsize=(16.5, 5.2))
ax.set_xlim(0, 16.5)
ax.set_ylim(0, 4.8)
ax.axis("off")

blocos = [
    (0.3, 1.6, 2.4, 1.8, "Dados Brutos\\nADA v1\\n(2.417 x 101)", "#E6EEF8"),
    (3.3, 1.6, 2.6, 1.8, "Split 80/20\\npor Dia UTC\\n+ Embargo 2h", "#FCE8D5"),
    (6.6, 1.6, 3.2, 1.8, "PreprocessadorADA*\\nDist. %, Winsor,\\nAtributos, Imputer,\\nOHE e Scaler", "#D9F0E3"),
    (10.5, 1.6, 2.6, 1.8, "Reducao*\\nPCA (95%/80%)\\nou AG (Nested)", "#EDE4F7"),
    (13.8, 1.6, 2.3, 1.8, "Modelo*\\nLogReg / RF\\n/ MLP", "#D6EAF8"),
]

for x, y, w, h, txt, cor in blocos:
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.14", facecolor=cor, edgecolor="#222222", linewidth=1.8)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=16, color="#111111")

setas = [(2.82, 2.5, 3.18, 2.5), (6.02, 2.5, 6.46, 2.5), (9.94, 2.5, 10.36, 2.5), (13.24, 2.5, 13.66, 2.5)]
for x1, y1, x2, y2 in setas:
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=2.5, color="#222222"))

# Moldura tracejada indicando etapas ajustadas apenas no treino
moldura = FancyBboxPatch((6.35, 1.15), 9.95, 2.7, boxstyle="round,pad=0.12", facecolor="none", edgecolor="#D55E00", linewidth=2.2, linestyle="--")
ax.add_patch(moldura)
ax.text(11.3, 0.55, "* Etapas dentro do Pipeline scikit-learn: ajustadas exclusivamente no treino de cada dobra (zero vazamento)", ha="center", va="center", fontsize=16, color="#B03A2E", fontweight="bold")
ax.set_title("F3. Diagrama do pipeline completo do dado bruto a previsao", fontsize=20, pad=12)
salvar_fig("F3_pipeline")


# --- F4. Antes e depois do ajuste (validacao cruzada, media +/- dp) ---
fig, ax = plt.subplots(figsize=(11.5, 6.5))
x = np.arange(len(MODELOS))
w = 0.34
f1_base_cv = float(df_padrao.loc[df_padrao["modelo"] == "Baseline", "f1_cv_media"].iloc[0])

vals_antes = [float(df_padrao.loc[df_padrao["modelo"] == m, "f1_cv_media"].iloc[0]) for m in MODELOS]
dps_antes = [float(df_padrao.loc[df_padrao["modelo"] == m, "f1_cv_dp"].iloc[0]) for m in MODELOS]
vals_depois = [float(df_melhores.loc[df_melhores["modelo"] == m, "f1_cv_media"].iloc[0]) for m in MODELOS]
dps_depois = [float(df_melhores.loc[df_melhores["modelo"] == m, "f1_cv_dp"].iloc[0]) for m in MODELOS]

b1 = ax.bar(x - w / 2, vals_antes, w, yerr=dps_antes, capsize=6, label="Padrao (antes)", color=[COR[m] for m in MODELOS], alpha=0.45, edgecolor="#111111")
b2 = ax.bar(x + w / 2, vals_depois, w, yerr=dps_depois, capsize=6, label="Ajustado (depois)", color=[COR[m] for m in MODELOS], alpha=0.95, edgecolor="#111111")
ax.axhline(f1_base_cv, color=COR["Baseline"], linestyle="--", linewidth=2.5, label=f"Baseline Dummy ({f1_base_cv:.3f})")

for bars, dps in ((b1, dps_antes), (b2, dps_depois)):
    for b, dp in zip(bars, dps):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + dp + 0.012, f"{h:.3f}", ha="center", va="bottom", fontsize=16, fontweight="bold")

topo_f4 = max([v + d for v, d in zip(vals_antes + vals_depois, dps_antes + dps_depois)])
ax.set_xticks(x)
ax.set_xticklabels(MODELOS)
ax.set_ylabel("F1-macro na CV (5 dobras por dia)")
ax.set_title("F4. Desempenho na validacao antes e depois do ajuste de hiperparametros", pad=12)
ax.set_ylim(0, topo_f4 + 0.16)
ax.legend(loc="upper center", ncol=3, frameon=True)
ax.grid(axis="y", alpha=0.3)
salvar_fig("F4_antes_depois_ajuste")


# --- F5. Sensibilidade a um hiperparametro (C na Regressao Logistica) ---
fig, ax = plt.subplots(figsize=(10, 6))
ax.semilogx(df_curva_val["C"], df_curva_val["treino_media"], marker="o", linestyle="--", color="#555555", label="Treino (CV)")
ax.fill_between(df_curva_val["C"], df_curva_val["treino_media"] - df_curva_val["treino_dp"], df_curva_val["treino_media"] + df_curva_val["treino_dp"], color="#555555", alpha=0.15)
ax.semilogx(df_curva_val["C"], df_curva_val["val_media"], marker="s", color=COR["LogisticRegression"], label="Validacao (CV)")
ax.fill_between(df_curva_val["C"], df_curva_val["val_media"] - df_curva_val["val_dp"], df_curva_val["val_media"] + df_curva_val["val_dp"], color=COR["LogisticRegression"], alpha=0.20)
ax.axhline(f1_base_cv, color=COR["Baseline"], linestyle=":", linewidth=2.0, label="Baseline Dummy")
ax.set_title("F5. Sensibilidade da Regressao Logistica ao parametro C (regularizacao)")
ax.set_xlabel("Parametro C (inverso da forca de regularizacao, escala log)")
ax.set_ylabel("F1-macro (media +/- dp)")
ax.legend(loc="lower right")
ax.grid(alpha=0.3)
salvar_fig("F5_sensibilidade_hiperparametro")


# --- F6. Variancia explicada pelo PCA ---
fig, ax = plt.subplots(figsize=(10, 6))
comp_eixo = np.arange(1, len(var_acum) + 1)
ax.plot(comp_eixo, var_acum * 100, color="#0072B2", linewidth=2.8, label="Variancia acumulada")
ax.axvline(k_95, color="#D55E00", linestyle="--", label=f"PCA 95% ({k_95} comp.)")
ax.axvline(k_menor, color="#009E73", linestyle="-.", label=f"PCA 80% ({k_menor} comp.)")
ax.axhline(95, color="#D55E00", linestyle=":", alpha=0.6)
ax.axhline(80, color="#009E73", linestyle=":", alpha=0.6)
ax.scatter([k_menor, k_95], [var_acum[k_menor - 1] * 100, var_acum[k_95 - 1] * 100], color=["#009E73", "#D55E00"], s=90, zorder=5)
ax.set_title("F6. Curva de variancia explicada acumulada do PCA (treino)")
ax.set_xlabel("Numero de componentes principais")
ax.set_ylabel("Variancia explicada acumulada (%)")
ax.set_ylim(0, 105)
ax.legend(loc="lower right")
ax.grid(alpha=0.3)
salvar_fig("F6_pca_variancia")


# --- F7. Dados em duas componentes principais (PC1 x PC2 no treino) ---
Z_2d = pca_full.transform(Z_tr)[:, :2]
fig, ax = plt.subplots(figsize=(10, 6.5))
cores_cls_map = {"Baixa": "#D55E00", "Neutro": "#8C8C8C", "Alta": "#009E73"}
marcadores_cls = {"Baixa": "v", "Neutro": "o", "Alta": "^"}
for idx_c, c in enumerate(CLASSES):
    m = (y_tr.values == idx_c)
    ax.scatter(Z_2d[m, 0], Z_2d[m, 1], alpha=0.45, s=28, label=c, color=cores_cls_map[c], marker=marcadores_cls[c])
ax.set_title("F7. Projecao dos dados de treino nas duas primeiras componentes do PCA")
ax.set_xlabel(f"PC1 ({pca_full.explained_variance_ratio_[0]*100:.1f}% da variancia)")
ax.set_ylabel(f"PC2 ({pca_full.explained_variance_ratio_[1]*100:.1f}% da variancia)")
ax.legend(title="Alvo (2h)")
ax.grid(alpha=0.3)
salvar_fig("F7_pca_2d")


# --- F8. Com e sem reducao no teste (F1-macro e tempo de treino) ---
fig, axes = plt.subplots(1, 2, figsize=(15, 6.5))
f1_base_te = float(df_t1.loc[df_t1["modelo"] == "Baseline", "f1_macro_teste"].iloc[0])

f1_sem = [float(df_t1[(df_t1["modelo"] == m) & (df_t1["versao"] == "ajustado")]["f1_macro_teste"].iloc[0]) for m in MODELOS]
f1_com = [float(df_t1[(df_t1["modelo"] == m) & (df_t1["versao"].str.startswith("ajustado +"))]["f1_macro_teste"].iloc[0]) for m in MODELOS]
t_sem = [float(df_t1[(df_t1["modelo"] == m) & (df_t1["versao"] == "ajustado")]["tempo_treino_s"].iloc[0]) for m in MODELOS]
t_com = [float(df_t1[(df_t1["modelo"] == m) & (df_t1["versao"].str.startswith("ajustado +"))]["tempo_treino_s"].iloc[0]) for m in MODELOS]

axes[0].bar(x - w / 2, f1_sem, w, label="Sem reducao", color=[COR[m] for m in MODELOS], alpha=0.95, edgecolor="#111111")
axes[0].bar(x + w / 2, f1_com, w, label="Com melhor reducao", color=[COR[m] for m in MODELOS], alpha=0.45, edgecolor="#111111", hatch="//")
axes[0].axhline(f1_base_te, color=COR["Baseline"], linestyle="--", linewidth=2.2, label=f"Baseline ({f1_base_te:.3f})")
axes[0].set_xticks(x)
axes[0].set_xticklabels(MODELOS, rotation=12)
axes[0].set_ylabel("F1-macro no teste")
axes[0].set_title("F1-macro no teste")
axes[0].set_ylim(0, max(f1_sem + f1_com + [f1_base_te]) * 1.48)
axes[0].legend(loc="upper center", frameon=True)
axes[0].grid(axis="y", alpha=0.3)

axes[1].bar(x - w / 2, t_sem, w, label="Sem reducao", color=[COR[m] for m in MODELOS], alpha=0.95, edgecolor="#111111")
axes[1].bar(x + w / 2, t_com, w, label="Com melhor reducao", color=[COR[m] for m in MODELOS], alpha=0.45, edgecolor="#111111", hatch="//")
axes[1].set_xticks(x)
axes[1].set_xticklabels(MODELOS, rotation=12)
axes[1].set_ylabel("Tempo de treino (s)")
axes[1].set_title("Tempo de treino")
axes[1].set_ylim(0, max(t_sem + t_com) * 1.38)
axes[1].legend(loc="upper right", frameon=True)
axes[1].grid(axis="y", alpha=0.3)

fig.suptitle("F8. Comparacao com e sem reducao de dimensionalidade no teste", fontsize=20, y=1.02)
plt.tight_layout()
salvar_fig("F8_com_sem_reducao")


# --- F9. Matriz de confusao normalizada por linha do modelo escolhido ---
cm_abs = confusion_matrix(df_pred_te["y_real"], df_pred_te["y_pred"], labels=CLASSES)
cm_norm = cm_abs / np.maximum(cm_abs.sum(axis=1, keepdims=True), 1)

fig, ax = plt.subplots(figsize=(8.5, 6.8))
im = ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=1)
ax.set_xticks(range(len(CLASSES)))
ax.set_yticks(range(len(CLASSES)))
ax.set_xticklabels(CLASSES)
ax.set_yticklabels(CLASSES)
for i in range(len(CLASSES)):
    for j in range(len(CLASSES)):
        cor_txt = "white" if cm_norm[i, j] > 0.55 else "#111111"
        ax.text(j, i, f"{cm_norm[i, j]*100:.1f}%\\n(n={cm_abs[i, j]})", ha="center", va="center", color=cor_txt, fontsize=16, fontweight="bold")
cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label("Proporcao por classe real", fontsize=16)
ax.set_xlabel("Classe prevista")
ax.set_ylabel("Classe real")
ax.set_title(f"F9. Erros no teste — {MODELO_ESCOLHIDO} ({VERSAO_ESCOLHIDA})", pad=14)
salvar_fig("F9_erros_modelo_escolhido")


# --- F10 (Complementar). Convergencia do Algoritmo Genetico (P1 Trilha B) ---
fig, ax1 = plt.subplots(figsize=(11, 6.0))
l1, = ax1.plot(df_ag_hist["avaliacoes"], df_ag_hist["melhor_f1_cv"], color="#009E73", linewidth=2.6, label="Melhor F1-macro CV (AG)")
ax1.set_xlabel("Avaliacoes acumuladas (orcamento = 5.000)")
ax1.set_ylabel("Melhor F1-macro CV", color="#009E73")
ax1.tick_params(axis="y", labelcolor="#009E73")
ax1.grid(alpha=0.3)

ax2 = ax1.twinx()
l2, = ax2.plot(df_ag_hist["avaliacoes"], df_ag_hist["n_atributos"], color="#D55E00", linestyle="--", linewidth=2.2, label="Atributos selecionados")
ax2.set_ylabel("Numero de atributos ativos", color="#D55E00")
ax2.tick_params(axis="y", labelcolor="#D55E00")
ax1.legend([l1, l2], [l1.get_label(), l2.get_label()], loc="center right", frameon=True)
ax1.set_title("F10. Convergencia do Algoritmo Genetico na selecao de indicadores", pad=12)
salvar_fig("F10_ag_convergencia")


# --- F11 (Complementar). Uso pratico: Filtro de confianca vs Regras simples ---
fig, ax = plt.subplots(figsize=(11, 5.8))
cenarios = df_uso_pratico["cenario"].tolist()
y_pos = np.arange(len(cenarios))
vals_u = df_uso_pratico["f1_macro"].values
cores_u = ["#0072B2", "#009E73", "#006B4F", "#8C8C8C", "#A6A6A6"]
bars = ax.barh(y_pos, vals_u, color=cores_u, edgecolor="#111111")
for b, v in zip(bars, vals_u):
    ax.text(v + 0.008, b.get_y() + b.get_height() / 2, f"{v:.3f}", va="center", fontsize=16)
ax.set_yticks(y_pos)
ax.set_yticklabels(cenarios)
ax.invert_yaxis()
ax.set_xlabel("F1-macro no conjunto de teste")
ax.set_xlim(0, max(vals_u) + 0.12)
ax.set_title("F11. Filtro de confianca operacional vs. regras heuristicas simples")
ax.grid(axis="x", alpha=0.3)
salvar_fig("F11_calibracao_e_filtro")

print("Todas as figuras e tabelas foram geradas com sucesso em:", PASTA_FIGURAS, "e", PASTA_RESULTADOS)
"""
    )

    nb = nbf.v4.new_notebook()
    nb["cells"] = celulas
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
    }
    return nb


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modo-true", action="store_true", help="Gera P2_ADA.ipynb com RODAR_BUSCAS=True")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(base_dir, "P2_ADA.ipynb")
    nb = montar_celulas(rodar_buscas=bool(args.modo_true))

    with open(out_path, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Notebook gerado com sucesso: {out_path} ({len(nb['cells'])} celulas, RODAR_BUSCAS={bool(args.modo_true)})")


if __name__ == "__main__":
    main()
