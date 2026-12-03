# Projeto 2 · Inteligência Artificial (POLI/UPE) — Cardano (ADA/USDT)

**Autor:** Wilson Estelito  
**Disciplina:** Inteligência Artificial — Prof. Emmanuel Andrade (2026.2)

Comparação de modelos supervisionados (**Regressão Logística**, **Random Forest** e **MLP** frente ao baseline **DummyClassifier**) com **PCA** e **Algoritmo Genético** (Nested CV) na classificação direcional de curto prazo (`target_2h`: *Baixa*, *Neutro*, *Alta*, limiar `±0,5%`) da Cardano (`ADA/USDT`).

## Acesso Rápido (Google Colab)
- **Notebook para reprodução rápida (`RODAR_BUSCAS = False`, ~15s):**  
  `https://colab.research.google.com/github/wilsoneng/disciplina-ia-projeto2-ada/blob/main/P2_ADA_modoFalse.ipynb`
- **Notebook completo (`RODAR_BUSCAS = True`, com todas as saídas salvas):** `P2_ADA.ipynb`

## Estrutura do Repositório
- `data/ada_snapshots_v1.csv` — Dataset congelado (`2.417` instâncias × `102` colunas, coleta real a cada 30 min via APIs públicas Binance, BingX e Coinalyze entre `2026-10-03` e `2026-12-03`).
- `dicionario_dados.md` — Dicionário completo de variáveis e unidades.
- `resultados/` — CSVs de validação cruzada, buscas de hiperparâmetros (`T2.csv`), reduções (`cv_reducao.csv`), convergência do AG (`ag_convergencia.csv`) e avaliação final no teste (`T1.csv`).
- `figuras/` — Figuras `F1` a `F11` (200 dpi, fonte ≥ 16 pt).
- `P2_Estelito_ADA_relatorio.pdf` / `.docx` — Relatório completo no template REPA.
- `P2_Estelito_ADA_slides.pdf` — Apresentação widescreen (9 slides de conteúdo + capa e final).
- `build_notebook.py`, `build_relatorio.py`, `build_slides.py` — Scripts reprodutíveis de geração.
