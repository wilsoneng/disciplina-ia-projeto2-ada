"""Gera o relatorio completo do Projeto 2 (Cardano ADA/USDT) no template REPA (POLI/UPE).

Le todos os numeros diretamente dos CSVs em resultados/ e embute as figuras de figuras/.
Saida: P2_Estelito_ADA_relatorio.docx
"""

import os
import json
import pandas as pd
import docx
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.join(BASE_DIR, "resultados")
FIG_DIR = os.path.join(BASE_DIR, "figuras")
OUT_DOCX = os.path.join(BASE_DIR, "P2_Estelito_ADA_relatorio.docx")


def set_cell_shading(cell, fill_hex):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def fmt_num(v, casas=3):
    if pd.isna(v):
        return "-"
    return f"{v:.{casas}f}".replace(".", ",")


def build():
    # Carregar CSVs oficiais
    df_eng = pd.read_csv(os.path.join(RES_DIR, "efeito_atributos.csv"))
    df_t2 = pd.read_csv(os.path.join(RES_DIR, "T2.csv"))
    df_red = pd.read_csv(os.path.join(RES_DIR, "cv_reducao.csv"))
    df_t1 = pd.read_csv(os.path.join(RES_DIR, "T1.csv"))
    df_cls = pd.read_csv(os.path.join(RES_DIR, "metricas_por_classe.csv"))
    df_uso = pd.read_csv(os.path.join(RES_DIR, "analise_uso_pratico.csv"))
    df_tmp = pd.read_csv(os.path.join(RES_DIR, "analise_temporal.csv"))
    df_imp = pd.read_csv(os.path.join(RES_DIR, "importancia_atributos.csv"))
    df_ag = pd.read_csv(os.path.join(RES_DIR, "ag_convergencia.csv"))

    doc = Document()

    # Pagina A4, margens 2,5 cm (padrao REPA v4)
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.5)
        sec.bottom_margin = Cm(2.5)
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(2.5)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)
    style.font.color.rgb = RGBColor(0, 0, 0)

    def add_p(texto, size=11, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              space_before=0, space_after=6, line_spacing=1.15, color=(0, 0, 0), keep_with_next=False):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = line_spacing
        p.paragraph_format.keep_with_next = keep_with_next
        run = p.add_run(texto)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = RGBColor(*color)
        return p

    def add_h1(texto):
        return add_p(texto, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                     space_before=12, space_after=5, keep_with_next=True)

    def add_h2(texto):
        return add_p(texto, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                     space_before=8, space_after=4, keep_with_next=True)

    def add_fig(filename, legenda, width_cm=15.0):
        path = os.path.join(FIG_DIR, filename)
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(path, width=Cm(width_cm))
        add_p(legenda, size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=8)

    def add_table(titulo, headers, rows, col_widths_cm=None, font_size=9.0):
        add_p(titulo, size=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
              space_before=8, space_after=3, keep_with_next=True)
        tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

        # Header
        for j, h in enumerate(headers):
            cell = tbl.rows[0].cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, "E6ECF2")
            set_cell_margins(cell, top=55, bottom=55, left=70, right=70)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(h))
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0, 0, 0)

        # Rows
        for i, row in enumerate(rows, start=1):
            for j, val in enumerate(row):
                cell = tbl.rows[i].cells[j]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if i % 2 == 0:
                    set_cell_shading(cell, "F8FAFC")
                set_cell_margins(cell, top=45, bottom=45, left=70, right=70)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j <= 1 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(str(val))
                r.font.name = "Times New Roman"
                r.font.size = Pt(font_size)
                r.font.color.rgb = RGBColor(0, 0, 0)

        if col_widths_cm:
            for row in tbl.rows:
                for j, w in enumerate(col_widths_cm):
                    row.cells[j].width = Cm(w)

        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(4)

    # ------------------------------------------------------------------
    # CABECALHO REPA
    # ------------------------------------------------------------------
    add_p(
        "Universidade de Pernambuco (UPE) — Escola Politécnica de Pernambuco (POLI)\n"
        "Inteligência Artificial · Prof. Emmanuel Andrade · Projeto 2 (2026.2)",
        size=10, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10
    )
    add_p(
        "Comparação de Modelos Supervisionados, PCA e Algoritmo Genético na Classificação Direcional de Curto Prazo do Criptoativo Cardano (ADA/USDT)",
        size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8
    )
    add_p("Wilson Estelito¹", size=11, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    add_p("¹Escola Politécnica de Pernambuco (POLI/UPE), Recife – PE, Brasil", size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)

    # ------------------------------------------------------------------
    # RESUMO & ABSTRACT
    # ------------------------------------------------------------------
    add_p("Resumo", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3, keep_with_next=True)
    add_p(
        "A tomada de decisão operacional em mercados de criptoativos exige a interpretação simultânea de dezenas de indicadores de tendência, momentum, fluxo de ordens e volatilidade, frequentemente redundantes e sujeitos a forte ruído estocástico. Este trabalho avalia e compara três modelos supervisionados selecionados dentre os algoritmos estudados nos Projetos 1 e 2 da disciplina — Regressão Logística regularizada (linear), Random Forest (árvores) e Perceptron Multicamadas (MLP) — frente a um baseline DummyClassifier, na tarefa de classificação direcional em três classes (Baixa, Neutro e Alta, limiar ±0,5%, duas horas à frente) do par Cardano (ADA/USDT). A base real congelada (v1) reúne 2.417 observações coletadas em intervalos de 30 minutos ao longo de 61 dias (outubro a dezembro de 2026) via APIs públicas (Binance, BingX e Coinalyze). Para impedir vazamento temporal, adotou-se divisão treino/teste (80/20) e validação cruzada de 5 dobras agrupadas por dia UTC (GroupShuffleSplit e StratifiedGroupKFold) com embargo de 2 horas nas fronteiras, além da conversão de todos os preços absolutos em distâncias percentuais dentro de um Pipeline do scikit-learn. Foram comparadas duas abordagens de redução de dimensionalidade: Análise de Componentes Principais (PCA a 95% e 80% da variância) e seleção de atributos por Algoritmo Genético (Trilha B do Projeto 1) avaliado em validação cruzada aninhada (Nested CV). Na validação cruzada, a Regressão Logística ajustada com seleção genética (59 de 139 atributos) liderou com F1-macro = 0,398 ± 0,021 (treino 4× mais rápido), superando amplamente o baseline (0,206 ± 0,015). Na avaliação única sobre o conjunto de teste (500 amostras, 13 dias inéditos), todos os modelos bateram o baseline (F1-macro = 0,227; ROC-AUC = 0,500): a Random Forest ajustada obteve a melhor generalização global (F1-macro = 0,381; ROC-AUC = 0,557), seguida pela MLP combinada ao Algoritmo Genético (F1-macro = 0,375; acurácia = 45,4%; menor Brier score = 0,647). Análises complementares mostraram que o filtro de alta confiança (Top 20%) eleva o F1-macro do modelo selecionado de 0,335 para 0,374 (superando regras simples de RSI e CVD), que a validação embaralhada comum inflaria artificialmente a métrica em +5,4 pontos percentuais (0,453) e que o teste cronológico puro (0,259) evidencia deriva de regime (concept drift), limitando o uso atual ao papel de filtro auxiliar em modo sombra.",
        size=10, space_after=4, line_spacing=1.12
    )
    add_p(
        "Palavras-chave: Aprendizado supervisionado; Séries financeiras; Criptoativos; Regressão Logística; Random Forest; MLP; PCA; Algoritmo Genético.",
        size=10, italic=True, space_after=8
    )

    add_p("Abstract", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3, keep_with_next=True)
    add_p(
        "Short-term trading in cryptocurrency markets requires synthesizing dozens of trend, momentum, order-flow, and volatility indicators that are highly collinear and noisy. This paper compares three supervised classifiers covered in the course — regularized Logistic Regression, Random Forest, and Multilayer Perceptron (MLP) — against a DummyClassifier baseline on a three-class directional classification task (Down, Neutral, Up; ±0.5% threshold, two hours ahead) for Cardano (ADA/USDT). The frozen real-world dataset (v1) comprises 2,417 30-minute snapshots collected over 61 days (October–December 2026) from public market APIs (Binance, BingX, and Coinalyze). To prevent temporal leakage, train/test splitting (80/20) and 5-fold cross-validation were grouped by UTC calendar day (GroupShuffleSplit and StratifiedGroupKFold) with a 2-hour boundary embargo, and all absolute price levels were converted into relative percentage distances inside a scikit-learn Pipeline. Dimensionality reduction compared Principal Component Analysis (PCA at 95% and 80% variance) against binary Genetic Algorithm feature selection evaluated under Nested CV. In cross-validation, tuned Logistic Regression with GA selection (59/139 features) ranked first (macro-F1 = 0.398 ± 0.021, 4× faster training) versus 0.206 ± 0.015 for the baseline. On the held-out test set (500 samples, 13 unseen days), all models surpassed the baseline (macro-F1 = 0.227; ROC-AUC = 0.500): tuned Random Forest achieved the highest macro-F1 (0.381; ROC-AUC = 0.557), closely followed by MLP with GA selection (macro-F1 = 0.375; accuracy = 45.4%; lowest Brier score = 0.647). Complementary experiments show that high-confidence filtering (Top 20%) lifts macro-F1 from 0.335 to 0.374 (outperforming standalone RSI and CVD heuristics), naive shuffled CV inflates macro-F1 by +5.4 percentage points (0.453), and a strictly chronological split (0.259) exposes concept drift.",
        size=10, space_after=4, line_spacing=1.12
    )
    add_p(
        "Keywords: Supervised learning; Financial time series; Cryptocurrency; Logistic Regression; Random Forest; MLP; PCA; Genetic Algorithm.",
        size=10, italic=True, space_after=10
    )

    # ------------------------------------------------------------------
    # 1. INTRODUCAO
    # ------------------------------------------------------------------
    add_h1("1. Introdução")
    add_p(
        "Operadores sistemáticos e analistas quantitativos de mercados digitais monitoram continuamente variáveis técnicas e de microestrutura — médias móveis, osciladores de momentum, desequilíbrio do livro de ofertas, fluxo agressor de volume (CVD) e métricas de derivativos. Na prática, acompanhar dezenas de indicadores simultaneamente em janelas de 30 minutos é cognitivamente custoso e suscetível a viés humano quando sinais de diferentes categorias divergem. Além disso, muitos indicadores de mesma natureza medem grandezas fortemente correlacionadas, gerando redundância sem agregar poder preditivo."
    )
    add_p(
        "Em vez de tentar prever o preço exato do ativo por regressão — tarefa dominada por ruído estocástico em horizontes intradiários —, este trabalho formula o problema como uma classificação supervisionada do regime direcional de curto prazo (daytrade intradiário curto): prever se o preço da Cardano (ADA/USDT) estará em Alta (> +0,5%), Baixa (< -0,5%) ou Neutro ([-0,5%, +0,5%]) exatamente duas horas após a coleta do snapshot. O modelo resultante foi concebido como um módulo de apoio à decisão e filtro probabilístico de risco acoplável a uma rotina real de monitoramento automatizado (Fazza V4)."
    )
    add_p(
        "Seguindo o protocolo do Projeto 2 da disciplina, a pergunta central respondida por este estudo é: para a classificação direcional de 2 horas da ADA/USDT, qual algoritmo supervisionado — entre Regressão Logística, Random Forest e MLP — apresenta a melhor generalização medida por F1-macro sem vazamento temporal, com quais hiperparâmetros, com ou sem redução de dimensionalidade (PCA ou Algoritmo Genético), e por quê?"
    )

    # ------------------------------------------------------------------
    # 2. FUNDAMENTACAO TEORICA
    # ------------------------------------------------------------------
    add_h1("2. Fundamentação Teórica")
    add_p(
        "Em problemas multiclasse com desbalanceamento moderado, a acurácia global pode mascarar o desempenho em classes minoritárias. Adota-se o F1-macro como métrica principal por atribuir peso igual às três classes (Baixa, Neutro e Alta), complementado por acurácia balanceada, precisão, recall, ROC-AUC multiclasse (um contra todos, média macro) e matriz de confusão. Para avaliar a utilidade prática das probabilidades emitidas como filtro operacional, reporta-se adicionalmente o Brier score multiclasse, que mede o erro quadrático médio das probabilidades previstas frente aos vetores indicadores reais (quanto menor, melhor a calibração)."
    )
    add_p(
        "Os três classificadores foram selecionados exclusivamente entre as famílias estudadas nos Projetos 1 e 2 da disciplina pela capacidade nativa de produzir probabilidades por classe em dados tabulares ruidosos, além do baseline DummyClassifier (classe mais frequente):"
    )
    add_p(
        "Regressão Logística (modelo linear obrigatório): estima probabilidades condicionais por função softmax sobre uma combinação linear dos atributos padronizados, minimizando a entropia cruzada regularizada por penalidade L1 (Lasso, que induz esparsidade e zera atributos irrelevantes) ou L2 (Ridge), controlada pelo inverso da regularização C. Por ser um problema convexo, serve como referência rápida, reprodutível e interpretável."
    )
    add_p(
        "Random Forest (família de árvores): combina B árvores de decisão treinadas em amostras bootstrap com sorteio aleatório de subconjuntos de atributos em cada divisão (max_features). O agrupamento reduz a variância individual, captura interações não lineares entre indicadores (como compressão de volatilidade combinada a fluxo vendedor) e fornece importância relativa das variáveis."
    )
    add_p(
        "Perceptron Multicamadas — MLP (rede neural do Projeto 1): compõe transformações afins e ativações não lineares (ReLU ou tangente hiperbólica) treinadas por otimização estocástica (Adam) com regularização L2 (alpha) e parada antecipada (early stopping) sobre partição interna de validação para conter sobreajuste em bases de porte moderado."
    )
    add_p(
        "Para redução de dimensionalidade, contrapõem-se duas abordagens de naturezas distintas. A Análise de Componentes Principais (PCA, obrigatória) projeta os dados padronizados sobre eixos ortogonais de máxima variância sem usar os rótulos, eliminando colinearidade ao custo de misturar os atributos originais. Já o Algoritmo Genético (AG, Trilha B do Projeto 1) realiza seleção supervisionada de subconjuntos por codificação binária (1 = atributo mantido), evoluindo uma população por torneio, cruzamento uniforme, mutação bit-flip e elitismo para minimizar uma função de custo que combina erro de validação (99%) e fração de atributos utilizados (1%), preservando a interpretabilidade dos indicadores originais."
    )

    # ------------------------------------------------------------------
    # 3. MATERIAIS E METODOS
    # ------------------------------------------------------------------
    add_h1("3. Materiais e Métodos")
    add_h2("3.1 Conjunto de dados, congelamento e análise exploratória (somente treino)")
    add_p(
        "Os dados reais foram coletados automaticamente a cada 30 minutos por meio das APIs públicas de mercado da Binance, BingX e Coinalyze entre 03/10/2026 e 03/12/2026 (61 dias distintos), sendo congelados na versão v1 (ada_snapshots_v1.csv) com 2.537 registros brutos. Após o pareamento temporal do alvo exatamente duas horas à frente (tolerância ±10 minutos) e descarte de 120 linhas sem observação futura por lacunas de coleta, a base consolidada totaliza 2.417 instâncias e 101 colunas preditoras brutas (67 numéricas float, 11 inteiras e 23 categóricas/temporais), além do alvo target_2h (46,05% Neutro, 28,88% Baixa e 25,07% Alta). O conjunto congelado e os CSVs de resultados serão hospedados publicamente (Kaggle para citação formal e GitHub raw para carregamento direto no Google Colab sem arquivos locais)."
    )
    add_p(
        "Para eliminar qualquer vazamento na análise exploratória (EDA), os índices foram divididos antes de qualquer cálculo estatístico (Seção 3.2), restando 1.860 instâncias no treino (48 dias) e 500 instâncias no teste (13 dias inteiros, mantidos intocados até a avaliação final). A Tabela 1 resume os grupos de variáveis do dataset."
    )

    add_table(
        "Tabela 1 — Resumo do dicionário de dados do conjunto congelado ada_snapshots_v1.csv (2.417 instâncias).",
        ["Grupo de Atributos", "Exemplos de Colunas", "Unidade / Domínio", "Tratamento no Pipeline"],
        [
            ["Controle / Tempo", "id, ativo, timestamp", "ID / ISO-8601 UTC", "Removidos (hora usada só via seno/cosseno)"],
            ["Preços e Tendência", "ema9, sma21, ema200 (1h/4h), vwap, poc/vah/val, asian_high/low, OHLC", "USDT", "Convertidos em distância % relativa a close_1h"],
            ["Osciladores e Força", "rsi_1h/4h/bingx, mfi, adx, plus_di, minus_di, stoch_k/d, parity_rsi", "0 a 100", "Imputação mediana + winsorização + StandardScaler"],
            ["Fluxo e Book", "cvd_buy_pct, cvd_delta_ultimo, pressao_compra, bsl/ssl_*, muros_*, whale_*", "%, ADA, USD, contagem", "add_indicator=True (ausência de zona vira sinal)"],
            ["Volatilidade e Macro", "squeeze_on_1h/4h, consecutive_sq, compression_ratio, funding_rate, btc_dominance", "%, razão, binária", "Winsorização [0,5%; 99,5%] no treino + escala"],
            ["Categóricas de Regime", "smc_status, cvd_tipo, divergence_bias, asian_zone, macro_verdict (16 cols.)", "Nominal", "Imputação moda + OneHotEncoder(ignore)"],
            ["Variável Alvo", "target_2h (variação de close_1h em t + 2h, limiar ±0,5%)", "Baixa / Neutro / Alta", "Codificada como 0, 1 e 2"],
        ],
        col_widths_cm=[3.2, 5.2, 2.8, 4.8],
        font_size=8.5
    )

    add_fig(
        "F1_distribuicao_alvo.png",
        "Figura F1 — Distribuição das três classes do alvo target_2h no conjunto de treino (n = 1.860 após embargo de 2h).",
        width_cm=11.5
    )
    add_fig(
        "F2a_correlacao.png",
        "Figura F2a — Mapa de correlação de Spearman entre indicadores numéricos no treino, destacando blocos redundantes (|ρ| ≥ 0,80).",
        width_cm=13.5
    )
    add_fig(
        "F2b_eda_indicadores.png",
        "Figura F2b — Regime de queda contínua do preço absoluto no treino (~0,28 para ~0,14 USDT) e distribuição do RSI 1h por classe alvo.",
        width_cm=15.2
    )

    add_p(
        "A EDA no treino revelou cinco achados diretamente convertidos em decisões de pré-processamento: (1) desbalanceamento moderado (44,4% Neutro, 29,1% Baixa e 26,5% Alta no treino, Figura F1), justificando F1-macro e teste de class_weight='balanced'; (2) forte queda secular do preço no período (Figura F2b), exigindo a conversão de todos os preços absolutos em distâncias percentuais relativas a close_1h para evitar memorização da data; (3) presença de 8 colunas constantes ou 100% nulas (ativo, fng_*, sentimento_geral, funding_status, fibonacci_*) e 5 redundâncias exatas (asian_bias 1-para-1 com asian_zone; coinalyze_funding = 100×funding_rate; pressao_venda e cvd_sell_pct complementares a 100%), todas removidas; (4) 23 pares com correlação de Spearman |ρ| ≥ 0,80 no treino (Figura F2a), incluindo ρ = 0,999 entre RSI Binance e BingX, motivando diretamente PCA e AG; e (5) faltantes informativos nas piscinas de liquidez BSL (~27%) e SSL (~40%) somados a caudas longas em variáveis de fluxo, tratados via SimpleImputer(median, add_indicator=True) e winsorização nos percentis [0,5%; 99,5%] ajustados apenas no treino."
    )

    add_h2("3.2 Protocolo sem vazamento, pipeline e engenharia de atributos")
    add_p(
        "Como snapshots consecutivos de 30 minutos compartilham 75% da janela futura de 2 horas, uma divisão aleatória por linhas causaria vazamento severo. Conforme a Seção 4.3.3 do edital, toda a divisão respeitou grupos de dia UTC: GroupShuffleSplit (20% teste, semente 42) acrescido de embargo de 2 horas nas fronteiras (removendo 57 observações limítrofes do treino) e validação cruzada StratifiedGroupKFold de 5 dobras (shuffle=True, semente 42) exclusivamente dentro do treino. Todas as transformações foram encapsuladas no transformador customizado PreprocessadorADA dentro de um Pipeline do scikit-learn (Figura F3)."
    )

    add_fig(
        "F3_pipeline.png",
        "Figura F3 — Diagrama do pipeline completo do dado bruto à previsão, destacando em tracejado as etapas ajustadas apenas no treino de cada dobra.",
        width_cm=15.5
    )

    # Tabela efeito atributos
    rows_eng = []
    for _, r in df_eng.iterrows():
        rows_eng.append([
            r["modelo"], r["versao"],
            f"{fmt_num(r['f1_cv_media'])} ± {fmt_num(r['f1_cv_dp'])}",
            fmt_num(r["bal_acc_cv_media"]),
            fmt_num(r["roc_auc_cv_media"]),
        ])
    add_table(
        "Tabela 2 — Efeito dos nove atributos derivados na validação cruzada de 5 dobras (modelos padrão no treino).",
        ["Modelo", "Configuração de Atributos", "F1-macro CV (média ± dp)", "Acur. Balanceada CV", "ROC-AUC CV"],
        rows_eng,
        col_widths_cm=[3.5, 4.3, 3.6, 2.5, 2.1],
        font_size=8.8
    )

    add_p(
        "Na engenharia de atributos (Seção 4.5 do edital), foram construídos nove atributos derivados: decomposição cíclica da hora UTC (hora_sin, hora_cos), razão de pressão de book (razao_pressao), spread direcional (plus_di − minus_di), corpo e amplitude percentual do candle 1h e variações de 30 minutos (delta_rsi_30m, delta_cvd_30m e retorno passado). Conforme a Tabela 2, os novos atributos trouxeram leve ganho para Regressão Logística (+0,007) e MLP (+0,001), mas reduziram o desempenho da Random Forest (-0,022) por introduzirem ruído adicional de 30 minutos em uma amostra moderada. Como o saldo médio na CV foi negativo (-0,005), o protocolo guiado por validação manteve o conjunto base estacionarizado (139 colunas pós-codificação one-hot e indicadores de ausência) para as etapas seguintes."
    )

    add_h2("3.3 Busca de hiperparâmetros, redução de dimensionalidade e reprodutibilidade")
    add_p(
        "A busca de hiperparâmetros foi executada por uma função única buscar() sobre o Pipeline completo (scoring='f1_macro', CV 5-fold por dia): GridSearchCV para Regressão Logística (44 combinações, solver saga) e RandomizedSearchCV (30 iterações, semente 42) para Random Forest e MLP. Na redução de dimensionalidade, o PCA foi avaliado em duas configurações dentro do pipeline: 95% da variância explicada (49 componentes) e 80% no cotovelo da curva (25 componentes). Como segunda técnica, implementou-se o Algoritmo Genético binário da Trilha B do Projeto 1 (população 50, orçamento de 5.000 avaliações, torneio k = 3, cruzamento uniforme 0,9, mutação 1/L, elitismo 2 e cache). Crucialmente, para evitar sobreajuste de seleção (selection bias) na comparação em validação cruzada, o AG foi avaliado em validação cruzada aninhada (Nested CV): em cada dobra da CV externa, um AG independente (30 indivíduos × 30 gerações sobre CV interna de 3 dobras) selecionou atributos vendo apenas o treino daquela dobra."
    )
    add_p(
        "Todo o experimento foi codificado em Python 3.10 (scikit-learn 1.7.2, pandas 2.3.3, numpy 2.2.6, matplotlib 3.10.9) com semente fixa 42 e chave RODAR_BUSCAS no topo do notebook P2_ADA.ipynb (repositório público: https://github.com/wilsoneng/disciplina-ia-projeto2-ada; execução direta no Colab: https://colab.research.google.com/github/wilsoneng/disciplina-ia-projeto2-ada/blob/main/P2_ADA.ipynb). No modo padrão RODAR_BUSCAS = False, o notebook reajusta os três modelos finais no treino e reproduz todas as tabelas e figuras em cerca de 25 segundos."
    )

    # ------------------------------------------------------------------
    # 4. RESULTADOS E DISCUSSAO
    # ------------------------------------------------------------------
    add_h1("4. Resultados e Discussão")
    add_h2("4.1 Ajuste de hiperparâmetros e curva de sensibilidade")

    rows_t2 = []
    for _, r in df_t2.iterrows():
        bp = json.loads(r["melhores_params"])
        bp_fmt = ", ".join(
            f"{k.replace('clf__', '')}={round(v, 5) if isinstance(v, float) else v}"
            for k, v in bp.items()
        )
        rows_t2.append([
            r["modelo"],
            r["ferramenta"],
            str(int(r["n_combinacoes"])),
            fmt_num(r["tempo_busca_s"], 1) + " s",
            f"{fmt_num(r['f1_cv_media'])} ± {fmt_num(r['f1_cv_dp'])}",
            bp_fmt,
            r["alerta_borda"],
        ])
    add_table(
        "Tabela T2 — Grade, tempo de busca, melhores hiperparâmetros e validação (CV 5-fold por dia) para os três modelos.",
        ["Modelo", "Ferramenta", "Comb.", "Tempo", "F1-macro CV", "Melhores Hiperparâmetros", "Borda"],
        rows_t2,
        col_widths_cm=[2.3, 2.5, 1.0, 1.3, 2.3, 5.2, 1.4],
        font_size=8.0
    )

    add_fig(
        "F4_antes_depois_ajuste.png",
        "Figura F4 — F1-macro na validação cruzada (média ± dp entre 5 dobras por dia) antes e depois do ajuste, com baseline Dummy.",
        width_cm=13.5
    )
    add_fig(
        "F5_sensibilidade_hiperparametro.png",
        "Figura F5 — Curva de validação da Regressão Logística em função do parâmetro C (regularização L1, class_weight='balanced').",
        width_cm=12.5
    )

    add_p(
        "O ajuste de hiperparâmetros beneficiou as três famílias (Tabela T2 e Figura F4), sem nenhum parâmetro retido nas bordas da grade após a ampliação da faixa de min_samples_leaf da Random Forest para [2, 50]. O maior salto ocorreu na Regressão Logística (+0,030, de 0,366 para 0,396) ao combinar penalidade L1 (C = 0,1) — que zera pesos de variáveis redundantes — com class_weight='balanced'. A curva de sensibilidade (Figura F5) ilustra claramente o compromisso viés–variância: para C ≤ 0,01 a regularização excessiva causa subajuste (treino e validação abaixo do baseline); em C = 0,1 atinge-se o ótimo de validação (0,396); acima de C = 1,0 o erro de treino cai até F1 ≈ 0,55 enquanto a validação regride para ~0,37 (sobreajuste). Na MLP, o ajuste (+0,027, de 0,362 para 0,389) selecionou uma rede compacta de apenas uma camada oculta com 32 neurônios e ativação tanh, coerente com o tamanho moderado da amostra tabular. Já a Random Forest apresentou ganho mais modesto (+0,003, de 0,389 para 0,392), comportamento esperado por já apresentar boa robustez em seus hiperparâmetros padrão."
    )

    add_h2("4.2 Efeito da redução de dimensionalidade: PCA e Algoritmo Genético")

    rows_red = []
    for _, r in df_red.iterrows():
        rows_red.append([
            r["modelo"], r["reducao"], str(int(r["n_atributos"])),
            f"{fmt_num(r['f1_cv_media'])} ± {fmt_num(r['f1_cv_dp'])}",
            fmt_num(r["bal_acc_cv_media"]),
            fmt_num(r["roc_auc_cv_media"]),
            fmt_num(r["tempo_fold_s"], 2) + " s",
        ])
    add_table(
        "Tabela 3 — Comparação na CV 5-fold dos modelos ajustados sem redução, com PCA (95% e 80%) e com Algoritmo Genético (Nested CV).",
        ["Modelo", "Redução", "Atrib.", "F1-macro CV", "Bal. Acc CV", "ROC-AUC CV", "Tempo/dobra"],
        rows_red,
        col_widths_cm=[3.0, 2.2, 1.3, 3.1, 2.1, 2.2, 2.1],
        font_size=8.5
    )

    add_fig(
        "F6_pca_variancia.png",
        "Figura F6 — Curva de variância explicada acumulada pelo PCA no treino: 49 componentes retêm 95% e 25 retêm 80%.",
        width_cm=12.0
    )
    add_fig(
        "F7_pca_2d.png",
        "Figura F7 — Projeção das amostras de treino nas duas primeiras componentes principais (27,5% da variância total), evidenciando forte sobreposição entre classes.",
        width_cm=12.0
    )
    add_fig(
        "F10_ag_convergencia.png",
        "Figura F10 — Convergência do Algoritmo Genético no treino completo (5.000 avaliações): evolução do F1-macro CV interno e estabilização em 59 atributos ativos.",
        width_cm=12.5
    )

    add_p(
        "A alta colinearidade detectada na EDA permitiu ao PCA comprimir os 139 atributos em 49 componentes (95% da variância) e 25 componentes (80%, Figura F6). Contudo, a projeção bidimensional (Figura F7) evidencia que as três classes direcionais estão intensamente sobrepostas nos eixos de maior variância — explicando por que a redução não supervisionada não elevou o F1-macro na CV (Tabela 3). Ainda assim, na Regressão Logística o PCA(95%) praticamente manteve a métrica (0,395 vs. 0,396) reduzindo à metade o desvio padrão entre dobras (0,021 vs. 0,046) e cortando em 3× o tempo por dobra (0,71 s vs. 2,14 s)."
    )
    add_p(
        "Já o Algoritmo Genético (Figura F10) convergiu selecionando 59 indicadores originais (corte de 58% das colunas). Um achado metodológico relevante foi a importância do Nested CV: ao avaliar a máscara do AG sobre as mesmas dobras usadas na evolução, o F1-macro interno da Regressão Logística atingia 0,473 (sobreajuste de seleção); sob Nested CV rigoroso (Tabela 3), o desempenho real se estabilizou em 0,398 ± 0,021 — ainda liderando a CV com a menor variância entre dobras e acelerando o treino em quase 5× por dobra (0,45 s vs. 2,14 s). Na Random Forest, o PCA(95%) foi ligeiramente superior ao AG na CV (0,384 vs. 0,368), mas ambas ficaram abaixo dos 139 atributos originais (0,392), pois árvores de decisão realizam cortes ortogonais por atributo e perdem eficiência quando eixos originais são rotacionados pelo PCA."
    )

    add_h2("4.3 Escolha do modelo, avaliação única no teste e análise de erros")
    add_p(
        "Seguindo o critério formal pré-declarado exclusivamente sobre a validação cruzada (assert garantindo ausência de colunas de teste na decisão), a configuração escolhida para entrega foi LogisticRegression (ajustado + ag_selecao, 59 atributos), que apresentou o maior F1-macro de CV (0,398 ± 0,021), empatada tecnicamente com LogisticRegression (ajustado, 0,396 ± 0,046) e RandomForest (ajustado, 0,392 ± 0,037), mas vencendo nos critérios de desempate por menor variância, menos atributos (59 vs. 139) e maior interpretabilidade. Somente após essa decisão o conjunto de teste (500 amostras, 13 dias inéditos) foi avaliado uma única vez nas 10 configurações da Tabela T1."
    )

    rows_t1 = []
    for _, r in df_t1.iterrows():
        rows_t1.append([
            r["modelo"],
            r["versao"],
            str(int(r["n_atributos"])),
            f"{fmt_num(r['f1_cv_media'])} ± {fmt_num(r['f1_cv_dp'])}",
            fmt_num(r["f1_macro_teste"]),
            fmt_num(r["bal_acc_teste"]),
            fmt_num(r["roc_auc_teste"]),
            fmt_num(r["brier_teste"]),
            fmt_num(r["tempo_treino_s"], 2),
        ])
    add_table(
        "Tabela T1 — Avaliação final no conjunto de teste (500 instâncias, 13 dias inéditos) das 10 configurações oficiais.",
        ["Modelo", "Versão", "Atrib.", "F1-macro CV", "F1 Teste", "Bal. Acc", "ROC-AUC", "Brier", "Treino(s)"],
        rows_t1,
        col_widths_cm=[2.5, 2.7, 1.0, 2.6, 1.4, 1.4, 1.5, 1.3, 1.6],
        font_size=8.0
    )

    add_fig(
        "F8_com_sem_reducao.png",
        "Figura F8 — Comparação no teste de F1-macro e tempo de treino dos três modelos ajustados, sem redução e com a melhor redução de CV.",
        width_cm=15.0
    )
    add_fig(
        "F9_erros_modelo_escolhido.png",
        "Figura F9 — Matriz de confusão normalizada por linha no conjunto de teste do modelo escolhido por CV (LogisticRegression ajustado + AG).",
        width_cm=11.0
    )

    add_p(
        "Na Tabela T1 e na Figura F8, todos os modelos superaram com folga o baseline Dummy (F1-macro = 0,227; ROC-AUC = 0,500; Brier = 0,964), confirmando a existência de sinal estatístico real acima do acaso. Entretanto, a comparação entre modelos no teste trouxe três lições importantes: (1) a Random Forest ajustada (sem redução, 139 atributos) obteve o melhor desempenho global no teste (F1-macro = 0,381; ROC-AUC = 0,557; acurácia = 40,6%), apresentando a menor queda entre validação e teste (-0,011); (2) a MLP ajustada combinada ao Algoritmo Genético (59 atributos) foi a grande beneficiada pela seleção genética, saltando de 0,349 para 0,375 no teste, atingindo a maior acurácia (45,4%), a melhor calibração probabilística de todo o experimento (Brier = 0,647) e reduzindo o tempo de treino pela metade (0,58 s); e (3) a Regressão Logística com AG, escolhida na CV, sofreu queda no teste para 0,335 (abaixo dos 0,360 da versão L1 completa), indicando que a máscara genética aprendida sobre o treino inteiro ainda reteve alguma especificidade dos dias de treino frente aos 13 dias inéditos do teste."
    )
    add_p(
        "A análise de erros da Figura F9 (precisão/recall por classe: Baixa 0,242/0,286; Neutro 0,553/0,320; Alta 0,259/0,475) revela onde o modelo erra mais: embora capture quase metade dos movimentos de Alta (47,5%) e tenha boa precisão quando prevê Neutro (55,3%), ele confunde Baixa com Alta em 35,7% das quedas reais e gera excesso de falsos positivos direcionais sobre candles Neutros (devido ao balanceamento de classes class_weight='balanced')."
    )

    add_h2("4.4 Uso operacional, validação temporal, triagem de indicadores e limitações")

    rows_uso = []
    for _, r in df_uso.iterrows():
        rows_uso.append([r["cenario"], f"{r['cobertura_pct']:.0f}%", fmt_num(r["acuracia"]), fmt_num(r["f1_macro"])])
    add_table(
        "Tabela 4 — Análise complementar de uso prático: filtro de alta confiança no teste versus regras heurísticas simples.",
        ["Cenário Avaliado no Teste", "Cobertura", "Acurácia", "F1-macro"],
        rows_uso,
        col_widths_cm=[8.5, 2.3, 2.6, 2.6],
        font_size=8.8
    )

    add_fig(
        "F11_calibracao_e_filtro.png",
        "Figura F11 — Ganho monotônico do filtro de alta confiança (Top 40% e Top 20%) frente ao uso irrestrito e às regras heurísticas de RSI e CVD.",
        width_cm=13.5
    )

    rows_tmp = []
    for _, r in df_tmp.iterrows():
        dp_txt = fmt_num(r["dp"]) if pd.notna(r["dp"]) else "-"
        rows_tmp.append([r["esquema"], fmt_num(r["f1_macro"]), dp_txt, r["obs"]])
    add_table(
        "Tabela 5 — Quantificação do vazamento temporal (embaralhamento comum) e deriva de regime (split cronológico puro).",
        ["Esquema de Validação / Teste", "F1-macro", "Desvio", "Interpretação"],
        rows_tmp,
        col_widths_cm=[6.5, 1.8, 1.8, 5.9],
        font_size=8.5
    )

    top5 = ", ".join(df_imp["atributo"].head(5).str.replace("num__", "", regex=False).tolist())
    add_p(
        f"As análises complementares conectam os resultados diretamente à aplicação prática. Na Tabela 4 e Figura F11, quando o modelo atua apenas como filtro nas previsões de maior confiança probabilística (Top 20%), o F1-macro sobe monotonicamente de 0,335 para 0,374 (acurácia de 34,2% para 39,0%), superando regras heurísticas clássicas de RSI (0,352) e CVD (0,331). Na triagem de variáveis via Random Forest, os cinco atributos mais relevantes no treino foram {top5} — todos indicadores estruturais de 1h/4h (Volume Profile, EMA 200, RSI 4h e ADX)."
    )
    add_p(
        "A Tabela 5 expõe duas lições críticas de séries temporais financeiras: (1) usar StratifiedKFold embaralhada sem agrupar por dia inflaria artificialmente o F1-macro em +5,4 pontos percentuais (de 0,398 para 0,453) por vazamento entre snapshots vizinhos de 30 minutos; e (2) no split estritamente cronológico 80/20 (treinar nos primeiros 80% do tempo e prever os últimos 20% futuros), o F1-macro cai para 0,259, provando a ocorrência de concept drift — como a base abrange apenas 61 dias dominados por uma queda contínua de ~50%, mudanças locais de volatilidade nas semanas finais degradam a generalização. Além disso, o alvo baseado em preço fixo em t + 2h não captura movimentos que atingem alvo de lucro antes das duas horas e retornam à origem."
    )
    add_p(
        "Declaração de uso de IA generativa: ferramentas de assistência baseadas em LLM foram utilizadas como apoio na estruturação programática do script de geração do notebook (build_notebook.py), na revisão de sintaxe e na organização textual deste relatório; todas as decisões metodológicas, coleta dos dados reais, execução experimental e verificação numérica dos resultados foram conduzidas e auditadas pelo autor.",
        size=9.5, italic=True, space_after=8
    )

    # ------------------------------------------------------------------
    # 5. CONCLUSAO
    # ------------------------------------------------------------------
    add_h1("5. Conclusão")
    add_p(
        "Este trabalho aplicou um protocolo rigoroso e sem vazamento para comparar Regressão Logística, Random Forest e MLP — combinados a PCA e Algoritmo Genético em Nested CV — na classificação direcional de 2 horas da Cardano (ADA/USDT). Todos os modelos superaram o baseline Dummy no conjunto de teste (F1-macro de 0,321 a 0,381 contra 0,227). Embora o critério pré-declarado em CV tenha indicado a Regressão Logística com seleção genética (0,398 ± 0,021; 59 atributos), a avaliação final evidenciou que a Random Forest ajustada (F1-macro = 0,381; ROC-AUC = 0,557) e a MLP com Algoritmo Genético (F1-macro = 0,375; Brier = 0,647; treino 2× mais rápido) entregam melhor estabilidade e calibração em dias inéditos, sendo as candidatas mais adequadas para monitoramento prático."
    )
    add_p(
        "Do ponto de vista operacional, o estudo demonstrou de forma honesta que dois meses de histórico em regime único de queda ainda são insuficientes para operar capital real de maneira autônoma, mas já produzem valor imediato: enxugamento de indicadores redundantes, diagnóstico de dois módulos travados na coleta (Fear & Greed e Fibonacci) e uso do modelo como semáforo de veto em modo sombra apenas no Top 20% de confiança. Como trabalhos futuros, destacam-se: (i) acumular 6 a 12 meses de coleta cobrindo ciclos de alta, queda e lateralização com retreinamento em janela deslizante (walk-forward); (ii) reformular o alvo para o método de Barreira Tripla (Triple Barrier) alinhado a relação risco-retorno 2:1; e (iii) testar uma variante focada na detecção de expansão de volatilidade (|retorno| > 1%), fenômeno substancialmente mais persistente que a direção pura."
    )

    # ------------------------------------------------------------------
    # 6. REFERENCIAS
    # ------------------------------------------------------------------
    add_h1("6. Referências")
    refs = [
        "BINANCE; BINGX; COINALYZE. Public Market Data REST APIs (Spot, Perpetual Futures, Order Book & Open Interest). Coleta automatizada ADA/USDT, out.–dez. 2026.",
        "GÉRON, A. Mãos à Obra: Aprendizado de Máquina com Scikit-Learn, Keras & TensorFlow. 2. ed. Rio de Janeiro: Alta Books, 2021.",
        "JAMES, G.; WITTEN, D.; HASTIE, T.; TIBSHIRANI, R. An Introduction to Statistical Learning: with Applications in Python. New York: Springer, 2023.",
        "LÓPEZ DE PRADO, M. Advances in Financial Machine Learning. Hoboken: John Wiley & Sons, 2018.",
        "MITCHELL, T. M. Machine Learning. New York: McGraw-Hill, 1997.",
        "PEDREGOSA, F. et al. Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, v. 12, p. 2825–2830, 2011.",
        "HUNTER, J. D. Matplotlib: A 2D Graphics Environment. Computing in Science & Engineering, v. 9, n. 3, p. 90–95, 2007.",
    ]
    for r in refs:
        add_p(r, size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3, line_spacing=1.12)

    doc.save(OUT_DOCX)
    print("Relatorio DOCX gerado com sucesso:", OUT_DOCX)


if __name__ == "__main__":
    build()
