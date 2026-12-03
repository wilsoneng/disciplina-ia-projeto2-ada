# Dicionario de Dados — `ada_snapshots_v1.csv`

- **Ativo:** Cardano (`ADA/USDT`)
- **Periodo congelado (v1):** `2026-10-03 03:10:14` ate `2026-12-02 23:40:13` (UTC)
- **Dimensoes:** 2417 instancias x 102 colunas
- **Frequencia nominal:** 30 minutos (coleta via APIs publicas Binance, BingX e Coinalyze)
- **Alvo (`target_2h`):** variacao percentual de `close_1h` exatamente 2 horas a frente (tolerancia +/-10 min), limiar `theta = 0.5%`.

| Coluna | Tipo | Faltantes (%) | Unidade / Dominio | Descricao |
|---|---|---:|---|---|
| `id` | `int64` | 0.00% | adimensional | Identificador sequencial do snapshot no banco original (descartar no modelo) |
| `timestamp` | `object` | 0.00% | ISO-8601 UTC | Data e hora UTC da coleta do snapshot (intervalo nominal de 30 min) |
| `ativo` | `object` | 0.00% | texto | Simbolo do par negociado (constante: ADAUSDT) |
| `mfi` | `float64` | 0.00% | 0 a 100 | Money Flow Index (14 periodos, 1h) |
| `adx` | `float64` | 0.00% | 0 a 100 | Average Directional Index (forca da tendencia, 1h) |
| `plus_di` | `float64` | 0.00% | 0 a 100 | Indicador direcional positivo (+DI, 1h) |
| `minus_di` | `float64` | 0.00% | 0 a 100 | Indicador direcional negativo (-DI, 1h) |
| `rsi_1h` | `float64` | 0.00% | 0 a 100 | Relative Strength Index no grafico de 1 hora (Binance) |
| `vwap` | `float64` | 0.00% | USDT | Volume Weighted Average Price (Binance) |
| `ema9_1h` | `float64` | 0.00% | USDT | Media Movel Exponencial de 9 periodos (1h) |
| `sma21_1h` | `float64` | 0.00% | USDT | Media Movel Simples de 21 periodos (1h) |
| `ema200_1h` | `float64` | 0.00% | USDT | Media Movel Exponencial de 200 periodos (1h, Binance) |
| `ema200_status_1h` | `object` | 0.00% | categorica | Posicao do preco frente a EMA 200 de 1h (ACIMA/ABAIXO) |
| `ema200_4h` | `float64` | 0.00% | USDT | Media Movel Exponencial de 200 periodos (4h) |
| `ema200_status_4h` | `object` | 0.00% | categorica | Posicao do preco frente a EMA 200 de 4h (ACIMA/ABAIXO) |
| `stoch_k_15m` | `float64` | 4.43% | 0 a 100 | Oscilador Estocastico linha %K no grafico de 15 min |
| `stoch_d_15m` | `float64` | 1.49% | 0 a 100 | Oscilador Estocastico linha %D no grafico de 15 min |
| `stoch_crossover_15m` | `object` | 0.00% | categorica | Cruzamento entre %K e %D no 15m (K_ACIMA_D/K_ABAIXO_D) |
| `vol_ratio_1h` | `float64` | 0.00% | razao | Razao entre volume atual e media de volume de 20 periodos (1h) |
| `rsi_bingx_1h` | `float64` | 0.17% | 0 a 100 | Relative Strength Index no grafico de 1 hora (BingX) |
| `ema200_bingx_1h` | `float64` | 0.17% | USDT | Media Movel Exponencial de 200 periodos (1h, BingX) |
| `ema200_status_bingx` | `object` | 0.17% | categorica | Posicao do preco frente a EMA 200 de 1h na BingX |
| `vwap_bingx` | `float64` | 0.17% | USDT | Volume Weighted Average Price (BingX) |
| `smc_status` | `object` | 0.00% | categorica | Regime de microestrutura/Smart Money (STABLE, STOP_HUNT_*, ABSORPTION) |
| `pressao_compra` | `float64` | 0.00% | % | Percentual de liquidez compradora no livro de ofertas (100 niveis) |
| `pressao_venda` | `float64` | 0.00% | % | Percentual de liquidez vendedora no livro de ofertas (100 niveis) |
| `status_imbalance` | `object` | 0.00% | categorica | Classificacao do desequilibrio do livro de ofertas |
| `prob_fakeout` | `float64` | 0.12% | % | Indice heuristico de risco de falso rompimento |
| `fng_valor` | `int64` | 0.00% | 0 a 100 | Indice Fear & Greed (constante no periodo coletado) |
| `fng_classificacao` | `object` | 0.00% | categorica | Classificacao textual do Fear & Greed (constante) |
| `sentimento_geral` | `object` | 0.00% | categorica | Classificacao de sentimento geral (constante) |
| `funding_rate` | `float64` | 0.41% | % | Taxa de financiamento de contratos perpetuos (Binance) |
| `funding_status` | `object` | 0.41% | categorica | Status textual do funding rate (constante/nulo) |
| `oi_change_pct_5m` | `float64` | 0.41% | % | Variacao percentual do Open Interest em 5 minutos |
| `oi_tendencia` | `object` | 0.41% | categorica | Tendencia categorica do Open Interest |
| `coinalyze_oi_atual` | `float64` | 0.08% | ADA | Open Interest agregado atual em unidades de ADA (Coinalyze) |
| `coinalyze_funding` | `float64` | 0.08% | % x 100 | Funding rate agregado (Coinalyze, 100x funding_rate) |
| `coinalyze_liquidacoes` | `float64` | 0.00% | % | Indicador agregado de liquidacoes/hit-rate (Coinalyze) |
| `poc_price` | `float64` | 0.08% | USDT | Point of Control do Volume Profile (168h) |
| `vah` | `float64` | 0.08% | USDT | Value Area High do Volume Profile (168h) |
| `val` | `float64` | 0.08% | USDT | Value Area Low do Volume Profile (168h) |
| `price_status` | `object` | 0.08% | categorica | Posicao do preco em relacao a area de valor (VALOR/DESCONTO/PREMIO) |
| `poc_distance_pct` | `float64` | 0.08% | % | Distancia percentual do preco atual ao POC |
| `cvd_dominante` | `object` | 0.04% | categorica | Lado dominante no Cumulative Volume Delta (1h) |
| `cvd_tipo` | `object` | 0.04% | categorica | Confirmacao ou divergencia entre preco e CVD |
| `cvd_buy_pct` | `float64` | 0.04% | % | Percentual de volume agressor de compra (CVD 1h) |
| `cvd_sell_pct` | `float64` | 0.04% | % | Percentual de volume agressor de venda (CVD 1h) |
| `cvd_delta_ultimo` | `float64` | 0.04% | ADA | Saldo liquido de volume (compra - venda) no ultimo candle 1h |
| `divergence_bias` | `object` | 0.00% | categorica | Vies agregado de divergencias multi-timeframe |
| `divergence_score` | `float64` | 0.00% | pontos | Escore numerico de divergencias (positivo bullish, negativo bearish) |
| `bsl_count` | `int64` | 0.00% | contagem | Quantidade de zonas de liquidez Buy-Side Liquidity acima do preco |
| `ssl_count` | `int64` | 0.00% | contagem | Quantidade de zonas de liquidez Sell-Side Liquidity abaixo do preco |
| `fibonacci_touching_key` | `int64` | 0.00% | binaria | Indicador binario de toque em nivel Fibonacci (constante = 0) |
| `fibonacci_nearest_ratio` | `object` | 100.00% | adimensional | Nivel Fibonacci mais proximo (100% nulo no periodo) |
| `fibonacci_nearest_price` | `object` | 100.00% | USDT | Preco do nivel Fibonacci mais proximo (100% nulo) |
| `muros_suspeitos_pct` | `float64` | 0.00% | % | Percentual de muros de book classificados como spoofing |
| `muros_reais_pct` | `float64` | 0.00% | % | Percentual de muros de book persistentes (reais) |
| `vanished_count` | `int64` | 0.00% | contagem | Numero de muros de liquidez que desapareceram desde o snapshot anterior |
| `whale_delta` | `float64` | 0.08% | USD | Saldo liquido de grandes ordens (whales) nas ultimas 1000 negociacoes |
| `whale_behavior` | `object` | 0.08% | categorica | Classificacao do fluxo de grandes ordens |
| `biggest_trade_usd` | `float64` | 0.08% | USD | Valor da maior negociacao individual recente |
| `biggest_trade_side` | `object` | 0.08% | categorica | Lado agressor da maior negociacao recente (buy/sell) |
| `asian_zone` | `object` | 0.08% | categorica | Posicao do preco em relacao ao intervalo da sessao asiatica |
| `asian_bias` | `object` | 0.08% | categorica | Vies do Asian Range (mapeamento 1-para-1 com asian_zone) |
| `asian_high` | `float64` | 0.08% | USDT | Maxima da sessao asiatica |
| `asian_low` | `float64` | 0.08% | USDT | Minima da sessao asiatica |
| `asian_range_pct` | `float64` | 0.08% | % | Amplitude percentual da sessao asiatica |
| `squeeze_on_1h` | `int64` | 0.00% | binaria | Indicador binario de Bollinger Squeeze ativo no 1h |
| `squeeze_on_4h` | `int64` | 0.00% | binaria | Indicador binario de Bollinger Squeeze ativo no 4h |
| `momentum_1h` | `int64` | 0.00% | binaria | Direcao binaria do momentum no 1h |
| `momentum_4h` | `int64` | 0.00% | binaria | Direcao binaria do momentum no 4h |
| `consecutive_sq` | `int64` | 0.00% | contagem | Numero de candles consecutivos em Bollinger Squeeze |
| `compression_ratio_1h` | `float64` | 0.08% | razao | Razao entre largura das Bandas de Bollinger e Canal de Keltner (1h) |
| `btc_dominance` | `float64` | 1.20% | % | Dominancia de mercado do Bitcoin (BTC.D) |
| `macro_verdict` | `object` | 0.04% | categorica | Classificacao do regime macro de correlacao cripto |
| `ethbtc_change_24h` | `float64` | 0.04% | % | Variacao percentual do par ETH/BTC em 24 horas |
| `btc_eth_pearson` | `float64` | 0.04% | -1 a 1 | Correlacao de Pearson entre BTC e ETH |
| `parity_ema200_status` | `object` | 0.12% | categorica | Posicao da paridade ADA/BTC frente a EMA 200 |
| `parity_rsi` | `float64` | 0.12% | 0 a 100 | RSI da paridade ADA/BTC |
| `rsi_4h` | `float64` | 0.00% | 0 a 100 | Relative Strength Index no grafico de 4 horas (Binance) |
| `stoch_k_4h` | `float64` | 3.10% | 0 a 100 | Oscilador Estocastico linha %K no grafico de 4h |
| `stoch_d_4h` | `float64` | 0.46% | 0 a 100 | Oscilador Estocastico linha %D no grafico de 4h |
| `open_1h` | `float64` | 0.00% | USDT | Preco de abertura do candle de 1 hora |
| `high_1h` | `float64` | 0.00% | USDT | Preco maximo do candle de 1 hora |
| `low_1h` | `float64` | 0.00% | USDT | Preco minimo do candle de 1 hora |
| `close_1h` | `float64` | 0.00% | USDT | Preco de fechamento/atual do candle de 1 hora (referencia do alvo) |
| `open_4h` | `float64` | 0.00% | USDT | Preco de abertura do candle de 4 horas |
| `high_4h` | `float64` | 0.00% | USDT | Preco maximo do candle de 4 horas |
| `low_4h` | `float64` | 0.00% | USDT | Preco minimo do candle de 4 horas |
| `close_4h` | `float64` | 0.00% | USDT | Preco de fechamento/atual do candle de 4 horas |
| `bsl_price` | `float64` | 27.18% | USDT | Preco da maior piscina BSL acima do preco (extraido de maior_bsl) |
| `bsl_dist_pct` | `float64` | 27.18% | % | Distancia percentual ate a maior piscina BSL |
| `bsl_usd_est` | `float64` | 27.18% | USD | Volume estimado em USD na maior piscina BSL |
| `ssl_price` | `float64` | 36.86% | USDT | Preco da maior piscina SSL abaixo do preco (extraido de maior_ssl) |
| `ssl_dist_pct` | `float64` | 36.86% | % | Distancia percentual ate a maior piscina SSL |
| `ssl_usd_est` | `float64` | 36.86% | USD | Volume estimado em USD na maior piscina SSL |
| `asian_raid_price` | `float64` | 0.08% | USDT | Nivel alvo de varredura de liquidez asiatica |
| `asian_raid_type` | `object` | 0.08% | categorica | Tipo de varredura esperada (RAID_BSL/RAID_SSL) |
| `rsi_1h_lag30m` | `float64` | 7.36% | 0 a 100 | RSI 1h observado no snapshot anterior (t - 30 min) |
| `cvd_buy_pct_lag30m` | `float64` | 7.32% | % | Percentual de compra CVD observado 30 min antes (t - 30 min) |
| `close_1h_lag30m` | `float64` | 7.36% | USDT | Preco close_1h observado 30 min antes (t - 30 min) |
| `target_2h` | `object` | 0.00% | 3 classes | VARIAVEL ALVO: regime direcional em t+2h (Alta > +0.5%, Baixa < -0.5%, Neutro entre [-0.5%, +0.5%]) |
