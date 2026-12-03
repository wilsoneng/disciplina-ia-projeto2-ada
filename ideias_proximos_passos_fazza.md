# Ideias e Proximos Passos Praticos — Machine Learning na ADA (Fazza V4)

Registro consolidado a partir dos achados do experimento supervisionado (`ada_snapshots_v1.csv`, 61 dias, 2.417 instancias validas).

---

## 1. Uso Imediato: Enxugamento do Painel e Correcao de Coletores
A analise exploratoria e a importancia de variaveis da Random Forest (`resultados/importancia_atributos.csv`) revelaram dois ganhos imediatos para o operacional:

- **Indicadores com maior poder informativo real na ADA:**
  1. Volume Profile: distancia percentual para `VAL`, `VAH` e `POC` (`dist_val_pct`, `dist_vah_pct`, `dist_poc_price_pct`).
  2. Estrutura de Tendencia: distancia para `EMA 200` (1H e 4H) e `VWAP`.
  3. Momentum e Forca: `RSI 4H`, `Stoch K 4H` e `ADX`.
  4. Derivativos e Sessao: `Open Interest` agregado (`coinalyze_oi_atual`), `Asian Range` (`asian_low`, `asian_raid_price`, `asian_range_pct`) e `ETH/BTC 24h`.
- **Redundancias puras e campos travados detectados na coleta:**
  - `asian_bias` e copia 1-para-1 de `asian_zone`.
  - `coinalyze_funding` e exatamente `100 x funding_rate`.
  - `pressao_venda = 100 - pressao_compra` e `cvd_sell_pct = 100 - cvd_buy_pct`.
  - Indicadores da BingX possuem correlacao `rho = 0,999` com a Binance.
  - **Bug operacional descoberto no radar:** `fng_valor` ficou travado em `50` (`Neutro`) e `fibonacci_nearest_*` / `fibonacci_touching_key` vieram 100% nulos/zero no periodo. Corrigir esses dois modulos no `run_robots.py` enriquecera muito a base futura.

---

## 2. Uso em Modo Sombra (Shadow Mode): Semaforo de Veto
Ainda **nao** e seguro operar capital real usando o classificador direcional como gatilho autonomo (apenas 61 dias em regime unico de queda de ~50%; `concept drift` observado no teste cronologico `F1 = 0,259`).

**Como usar sem risco hoje:**
- Acoplar `RandomForest (ajustado)` e `MLP + AG` ao radar de 30 min em modo silencioso (*shadow mode*), emitindo aviso **apenas quando a probabilidade estiver no Top 20% de confianca** (faixa onde o F1-macro subiu de `0,335` para `0,374`, superando regras de RSI e CVD).
- Quando o operador planejar uma entrada e o modelo apontar alta confianca na direcao oposta, acende um **alerta de conflito / veto preventivo**.
- Registrar esses alertas em log por 30 a 60 dias para validar se o filtro realmente evita stops antes de dar peso real.

---

## 3. Evolucoes de Alto Impacto (Apos a Apresentacao da Disciplina)

### A) Detector de Regime de Volatilidade / Explosao (Mais facil de acertar com 2 meses)
Em vez de prever a direcao (*sobe ou cai?*), treinar o classificador para prever **expansao de volatilidade** nas proximas 2h a 4h (`|retorno| > 1,0%` vs. mercado lateral morto):
- Volatilidade e muito mais persistente e previsivel que direcao (costuma atingir ROC-AUC de `0,70` a `0,80` mesmo com bases curtas).
- **Utilidade direta no trade:** funciona como radar de oportunidade (*"vai estourar volatilidade, acompanhe o grafico"* vs. *"mercado travado, fique fora para evitar stops em lateralidade"*).

### B) Alvo Alinhado a Operacao Real (Triple Barrier / 2R)
Substituir o rotulo por horario fixo (`close` exato em `t + 2h`) pelo metodo de **Barreira Tripla** (Lopez de Prado):
- **Classe Long (+1):** preco toca `+1,5%` ou `+2,0%` (Take Profit) antes de tocar `-0,75%` ou `-1,0%` (Stop Loss) dentro de uma janela de ate 8h/12h (alinhado a lei de **2R**).
- **Classe Short (-1):** analogo para venda.
- **Classe Neutro (0):** expiracao de tempo sem atingir alvo com R:R valido.

### C) Acumulo Multi-Regime e Retreinamento em Janela Deslizante
- Manter o cron do `radar_horario.py` gravando ate atingir **6 a 12 meses** (~9.000 a 17.000 snapshots), cobrindo ciclos de alta, queda e lateralizacao.
- Em producao, adotar **retreinamento periodico em janela deslizante (Walk-Forward)** a cada 15 ou 30 dias para mitigar *concept drift*.
