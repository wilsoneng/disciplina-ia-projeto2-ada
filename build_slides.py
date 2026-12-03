"""Gera apresentacao de 9 slides de conteudo + Capa + Slide Final (11 paginas, 16:9 PDF)
seguindo rigorosamente a Secao 11 do Edital do Projeto 2 (POLI/UPE · Prof. Emmanuel Andrade).

Saida: P2_Estelito_ADA_slides.pdf
"""

import os
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle, Paragraph
from reportlab.lib.styles import ParagraphStyle
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(BASE_DIR, "figuras")
OUT_PDF = os.path.join(BASE_DIR, "P2_Estelito_ADA_slides.pdf")

# Dimensao widescreen 16:9 exata (13,33 x 7,5 pol.)
W = 13.333 * inch
H = 7.5 * inch

# Paleta institucional POLI/UPE (alto contraste para projetor)
C_BG = colors.HexColor("#FFFFFF")
C_CARD = colors.HexColor("#F4F8FC")
C_NAVY = colors.HexColor("#0A2540")
C_BLUE = colors.HexColor("#004B87")
C_CYAN = colors.HexColor("#0284C7")
C_GREEN = colors.HexColor("#059669")
C_ORANGE = colors.HexColor("#D55E00")
C_TEXT = colors.HexColor("#1E293B")
C_MUTED = colors.HexColor("#52667A")
C_BORDER = colors.HexColor("#CBD5E1")


def draw_header_footer(c, tag_secao, titulo, num_slide=None):
    # Fundo limpo
    c.setFillColor(C_BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    # Faixa superior sutil
    c.setFillColor(C_BLUE)
    c.rect(0, H - 0.10 * inch, W, 0.10 * inch, stroke=0, fill=1)

    # Badge de secao
    c.setFillColor(C_CYAN)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.55 * inch, H - 0.48 * inch, tag_secao.upper())

    # Titulo conclusivo (com quebra automatica via Paragraph)
    st_title = ParagraphStyle(
        "t", fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=C_NAVY
    )
    p = Paragraph(titulo, st_title)
    pw, ph = p.wrap(W - 1.1 * inch, 0.9 * inch)
    p.drawOn(c, 0.55 * inch, H - 0.58 * inch - ph)

    # Linha divisoria
    y_div = H - 0.68 * inch - ph
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(1.0)
    c.line(0.55 * inch, y_div, W - 0.55 * inch, y_div)

    # Rodape discreto e numerado
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(0.7)
    c.line(0.55 * inch, 0.45 * inch, W - 0.55 * inch, 0.45 * inch)
    c.setFillColor(C_MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(0.55 * inch, 0.22 * inch, "POLI/UPE · Inteligência Artificial · Projeto 2 (ADA/USDT) · Wilson Estelito")
    if num_slide is not None:
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(C_BLUE)
        c.drawRightString(W - 0.55 * inch, 0.22 * inch, f"Slide {num_slide} / 9")

    return y_div


def draw_image_fit(c, img_name, x, y, max_w, max_h, border=True):
    path = os.path.join(FIG_DIR, img_name)
    im = Image.open(path)
    iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    dw, dh = iw * ratio, ih * ratio
    ox = x + (max_w - dw) / 2.0
    oy = y + (max_h - dh) / 2.0
    if border:
        c.setFillColor(colors.white)
        c.setStrokeColor(C_BORDER)
        c.setLineWidth(1.0)
        c.roundRect(ox - 4, oy - 4, dw + 8, dh + 8, 6, stroke=1, fill=1)
    c.drawImage(path, ox, oy, width=dw, height=dh, preserveAspectRatio=True, mask="auto")


def draw_bullets(c, itens, x, y_top, width, font_size=15, gap=14):
    st = ParagraphStyle(
        "b", fontName="Helvetica", fontSize=font_size, leading=font_size * 1.35, textColor=C_TEXT
    )
    y = y_top
    for txt in itens:
        p = Paragraph(f"<b><font color='#0284C7'>▸</font></b>  {txt}", st)
        pw, ph = p.wrap(width, 3 * inch)
        p.drawOn(c, x, y - ph)
        y -= (ph + gap)
    return y


def draw_card(c, x, y, w, h, title, body, accent=C_BLUE):
    c.setFillColor(C_CARD)
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(1.0)
    c.roundRect(x, y, w, h, 8, stroke=1, fill=1)
    c.setFillColor(accent)
    c.roundRect(x, y + h - 0.08 * inch, w, 0.08 * inch, 3, stroke=0, fill=1)

    st_h = ParagraphStyle("ch", fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=C_NAVY)
    p_h = Paragraph(title, st_h)
    _, ph = p_h.wrap(w - 0.36 * inch, 0.8 * inch)
    p_h.drawOn(c, x + 0.18 * inch, y + h - 0.24 * inch - ph)

    st_b = ParagraphStyle("cb", fontName="Helvetica", fontSize=13.5, leading=18, textColor=C_TEXT)
    p_b = Paragraph(body, st_b)
    _, pb = p_b.wrap(w - 0.36 * inch, h - ph - 0.4 * inch)
    p_b.drawOn(c, x + 0.18 * inch, y + h - 0.34 * inch - ph - pb)


def build_slides():
    c = canvas.Canvas(OUT_PDF, pagesize=(W, H))
    c.setTitle("Projeto 2 - IA - Classificacao Direcional ADA/USDT")

    # ==================================================================
    # CAPA (0:30)
    # ==================================================================
    c.setFillColor(C_NAVY)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    # Barra lateral azul vibrante
    c.setFillColor(C_CYAN)
    c.rect(0, 0, 0.28 * inch, H, stroke=0, fill=1)

    c.setFillColor(colors.HexColor("#7DD3FC"))
    c.setFont("Helvetica-Bold", 14)
    c.drawString(0.85 * inch, H - 1.15 * inch, "UNIVERSIDADE DE PERNAMBUCO · ESCOLA POLITÉCNICA (POLI/UPE)")
    c.setFont("Helvetica", 13)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.85 * inch, H - 1.48 * inch, "Inteligência Artificial · Prof. Emmanuel Andrade · Projeto 2 (2026.2)")

    st_cap = ParagraphStyle("cap", fontName="Helvetica-Bold", fontSize=32, leading=39, textColor=colors.white)
    p_cap = Paragraph(
        "Comparação de Modelos Supervisionados, PCA e Algoritmo Genético na Classificação Direcional de Curto Prazo da Cardano (ADA/USDT)",
        st_cap
    )
    _, ph = p_cap.wrap(W - 1.8 * inch, 3.0 * inch)
    p_cap.drawOn(c, 0.85 * inch, H - 2.35 * inch - ph)

    c.setStrokeColor(C_CYAN)
    c.setLineWidth(2.5)
    c.line(0.85 * inch, 2.25 * inch, 4.5 * inch, 2.25 * inch)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(0.85 * inch, 1.72 * inch, "Autor: Wilson Estelito")
    c.setFont("Helvetica", 14)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(0.85 * inch, 1.32 * inch, "Dataset: ada_snapshots_v1.csv (2.417 instâncias reais · APIs Binance, BingX e Coinalyze)")
    c.drawString(0.85 * inch, 0.96 * inch, "Modelos: Dummy · Regressão Logística · Random Forest · MLP  |  Redução: PCA + Algoritmo Genético")
    c.showPage()

    # ==================================================================
    # SLIDE 1 — APRESENTACAO (0:45)
    # ==================================================================
    y_top = draw_header_footer(
        c, "1 · Apresentação",
        "Classificação direcional de 2h na ADA/USDT com protocolo sem vazamento", 1
    )

    draw_card(
        c, 0.65 * inch, 4.15 * inch, 12.0 * inch, 1.65 * inch,
        "O projeto em uma frase",
        "Avaliar, sob validação temporal agrupada por dia, qual modelo supervisionado (<b>Regressão Logística</b>, <b>Random Forest</b> ou <b>MLP</b>) melhor prevê o regime direcional de 2 horas da Cardano (ADA/USDT), com quais hiperparâmetros e qual o impacto de <b>PCA</b> versus <b>Algoritmo Genético</b>.",
        accent=C_CYAN
    )
    draw_card(
        c, 0.65 * inch, 1.15 * inch, 3.8 * inch, 2.65 * inch,
        "Problema real",
        "<b>Classificação (3 classes):</b><br/>Baixa (&lt; -0,5%), Neutro e Alta (&gt; +0,5%) em t + 2h.<br/><br/><b>Métrica principal:</b> F1-macro.",
        accent=C_BLUE
    )
    draw_card(
        c, 4.75 * inch, 1.15 * inch, 3.8 * inch, 2.65 * inch,
        "Dados reais (v1)",
        "<b>2.417 snapshots</b> (30 min) coletados em 61 dias via APIs públicas.<br/><br/>101 colunas brutas de tendência, fluxo de ordens e volatilidade.",
        accent=C_GREEN
    )
    draw_card(
        c, 8.85 * inch, 1.15 * inch, 3.8 * inch, 2.65 * inch,
        "Pergunta respondida",
        "Qual modelo entregar, com quais hiperparâmetros, com ou sem redução (PCA/AG) — e se ele já pode operar capital real.",
        accent=C_ORANGE
    )
    c.showPage()

    # ==================================================================
    # SLIDE 2 — CONTEXTO E DATASET (1:30)
    # ==================================================================
    y_top = draw_header_footer(
        c, "2 · Contexto e Dataset",
        "Base própria de 2.417 snapshots reais da ADA com alvo moderadamente desbalanceado", 2
    )
    draw_bullets(c, [
        "<b>Quem usa e para quê:</b> operador sistemático (Fazza V4) usando a probabilidade prevista como <b>filtro de veto</b> em daytrade curto (2h).",
        "<b>Fonte citada:</b> coleta contínua via APIs públicas <b>Binance, BingX e Coinalyze</b> (out.–dez./2026), congelada em CSV público (Kaggle/GitHub).",
        "<b>Dimensões e alvo:</b> 2.417 instâncias × 101 colunas (139 após OHE/indicadores); alvo <b>target_2h</b>: Neutro 46,1%, Baixa 28,9% e Alta 25,1%."
    ], 0.55 * inch, y_top - 0.35 * inch, 5.2 * inch, font_size=15, gap=22)

    draw_image_fit(c, "F1_distribuicao_alvo.png", 6.0 * inch, 0.75 * inch, 6.8 * inch, y_top - 1.0 * inch)
    c.showPage()

    # ==================================================================
    # SLIDE 3 — ANALISE EXPLORATORIA (1:30)
    # ==================================================================
    y_top = draw_header_footer(
        c, "3 · Análise Exploratória (somente treino)",
        "Queda de 50% do preço e 23 pares redundantes ditaram a estacionarização e o PCA", 3
    )
    draw_bullets(c, [
        "<b>Achado 1 — Tendência de queda (~0,28 → ~0,14 USDT):</b> preços absolutos foram convertidos em <b>distâncias % a close_1h</b> para não memorizar a data.",
        "<b>Achado 2 — Alta colinearidade:</b> 8 colunas constantes/nulas, 5 cópias exatas e <b>23 pares com |ρ| ≥ 0,80</b> (ex.: RSI Binance vs. BingX = 0,999).",
        "<b>Achado 3 — Faltantes informativos:</b> ausência de zonas BSL (27%) e SSL (40%) preservada via <i>add_indicator=True</i>."
    ], 0.55 * inch, y_top - 0.35 * inch, 5.0 * inch, font_size=14.5, gap=20)

    draw_image_fit(c, "F2a_correlacao.png", 5.8 * inch, 0.68 * inch, 7.0 * inch, y_top - 0.85 * inch)
    c.showPage()

    # ==================================================================
    # SLIDE 4 — METODOLOGIA: PIPELINE (2:00)
    # ==================================================================
    y_top = draw_header_footer(
        c, "4 · Metodologia · Pipeline sem Vazamento",
        "Divisão agrupada por dia UTC com embargo de 2h evitou +5,4 p.p. de vazamento", 4
    )
    draw_image_fit(c, "F3_pipeline.png", 0.55 * inch, 2.55 * inch, 12.2 * inch, y_top - 2.75 * inch, border=False)

    draw_bullets(c, [
        "<b>Divisão anti-vazamento:</b> 80/20 por dia UTC (48 dias treino / 13 dias teste) + <b>embargo de 2h</b> nas fronteiras (57 linhas removidas) e CV <i>StratifiedGroupKFold</i> (5 dobras, seed 42).",
        "<b>Engenharia de atributos testada:</b> 9 derivados (hora cíclica, razão de book, spread DI, deltas 30m) tiveram Δ médio = -0,005 na CV → mantida a base estacionarizada (139 colunas).",
        "<b>Tudo no Pipeline:</b> winsorização [0,5%; 99,5%], imputação mediana + indicador, One-Hot, <i>StandardScaler</i> e redução ajustados apenas no treino."
    ], 0.55 * inch, 2.35 * inch, 12.2 * inch, font_size=13.5, gap=10)
    c.showPage()

    # ==================================================================
    # SLIDE 5 — METODOLOGIA: MODELOS E BUSCA (1:30)
    # ==================================================================
    y_top = draw_header_footer(
        c, "5 · Metodologia · Modelos e Busca de Hiperparâmetros",
        "Três famílias dos editais comparadas sobre o Pipeline completo (F1-macro)", 5
    )

    # Tabela curta <= 5 linhas x 5 colunas (regra Secao 10)
    dados_t5 = [
        ["Modelo", "Busca (CV 5-fold)", "Comb.", "Principais Hiperparâmetros", "Tempo"],
        ["DummyClassifier", "Baseline obrigatório", "1", "strategy = most_frequent", "0,3 s"],
        ["LogisticRegression", "GridSearchCV", "44", "C [1e-3..100], penalty {L1,L2}, class_weight", "101,7 s"],
        ["RandomForest", "RandomizedSearchCV", "30", "n_est {200..800}, leaf {2..50}, max_feat, depth", "223,6 s"],
        ["MLP (Projeto 1)", "RandomizedSearchCV", "30", "camadas {(32,)..(128,64)}, alpha, lr, tanh/relu", "58,0 s"],
    ]
    tbl = Table(dados_t5, colWidths=[2.3 * inch, 2.3 * inch, 0.9 * inch, 5.4 * inch, 1.2 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_CARD]),
        ("GRID", (0, 0), (-1, -1), 0.8, C_BORDER),
        ("ALIGN", (2, 0), (2, -1), "CENTER"),
        ("ALIGN", (4, 0), (4, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
    ]))
    tw, th = tbl.wrap(12.2 * inch, 3.8 * inch)
    tbl.drawOn(c, 0.55 * inch, y_top - 0.45 * inch - th)

    draw_bullets(c, [
        "<b>Função única buscar():</b> otimiza o Pipeline inteiro com <i>scoring='f1_macro'</i>; nenhum hiperparâmetro ficou preso em borda após ampliar <i>min_samples_leaf</i>.",
        "<b>Duas reduções avaliadas:</b> PCA obrigatório (95% = 49 comp. e 80% = 25 comp.) e <b>Algoritmo Genético</b> (Trilha B do P1, 5.000 av.) sob <b>Nested CV</b>."
    ], 0.55 * inch, y_top - 0.85 * inch - th, 12.2 * inch, font_size=14.5, gap=14)
    c.showPage()

    # ==================================================================
    # SLIDE 6 — RESULTADOS: AJUSTE (2:00)
    # ==================================================================
    y_top = draw_header_footer(
        c, "6 · Resultados · Ajuste de Hiperparâmetros",
        "Ajuste elevou os três modelos acima do baseline, com pico claro em C = 0,1 (L1)", 6
    )
    draw_image_fit(c, "F4_antes_depois_ajuste.png", 0.50 * inch, 2.05 * inch, 6.05 * inch, y_top - 2.30 * inch)
    draw_image_fit(c, "F5_sensibilidade_hiperparametro.png", 6.75 * inch, 2.05 * inch, 6.05 * inch, y_top - 2.30 * inch)

    draw_bullets(c, [
        "<b>Ganhos na CV:</b> LogReg +0,030 (0,396 ± 0,046 com L1 e balanced), MLP +0,027 (0,389 ± 0,026 com rede enxuta de 32 neurônios tanh) e RF +0,003 (0,392 ± 0,037).",
        "<b>Curva F5:</b> C ≤ 0,01 gera subajuste; C = 0,1 atinge o máximo de validação; C &gt; 1 abre sobreajuste (treino → 0,55, validação cai para 0,37)."
    ], 0.55 * inch, 1.82 * inch, 12.2 * inch, font_size=13.5, gap=10)
    c.showPage()

    # ==================================================================
    # SLIDE 7 — RESULTADOS: REDUCAO DE DIMENSIONALIDADE (2:00)
    # ==================================================================
    y_top = draw_header_footer(
        c, "7 · Resultados · Redução de Dimensionalidade (PCA e AG)",
        "AG cortou 58% dos atributos e acelerou LogReg em 4× e MLP em 2×; PCA prejudicou RF", 7
    )
    draw_image_fit(c, "F6_pca_variancia.png", 0.50 * inch, 2.05 * inch, 5.45 * inch, y_top - 2.30 * inch)
    draw_image_fit(c, "F8_com_sem_reducao.png", 6.15 * inch, 2.05 * inch, 6.65 * inch, y_top - 2.30 * inch)

    draw_bullets(c, [
        "<b>PCA (49 e 25 comp.):</b> manteve LogReg na CV (0,395 ± 0,021), mas derrubou a Random Forest no teste (0,381 → 0,321) ao rotacionar os eixos originais.",
        "<b>Algoritmo Genético (Nested CV, 59 atrib.):</b> liderou a CV na LogReg (0,398 ± 0,021, 4× mais rápida) e impulsionou a <b>MLP no teste (0,349 → 0,375; Brier 0,647)</b>."
    ], 0.55 * inch, 1.82 * inch, 12.2 * inch, font_size=13.5, gap=10)
    c.showPage()

    # ==================================================================
    # SLIDE 8 — RESULTADOS: COMPARACAO FINAL NO TESTE (2:00)
    # ==================================================================
    y_top = draw_header_footer(
        c, "8 · Resultados · Avaliação Única no Teste (n = 500)",
        "RF liderou no teste (0,381) e MLP+AG teve melhor calibração; filtro Top 20% bateu RSI", 8
    )

    # Tabela T1 resumida <= 5 linhas x 5 colunas
    dados_t8 = [
        ["Configuração (Teste)", "Atrib.", "F1 CV", "F1 Teste", "AUC / Brier"],
        ["Baseline Dummy", "139", "0,206 ± 0,015", "0,227", "0,500 / 0,964"],
        ["LogReg + AG ★ (CV)", "59", "0,398 ± 0,021", "0,335", "0,548 / 0,685"],
        ["MLP + AG", "59", "0,377 ± 0,035", "0,375", "0,543 / 0,647"],
        ["RandomForest ajust.", "139", "0,392 ± 0,037", "0,381", "0,557 / 0,661"],
    ]
    tbl8 = Table(dados_t8, colWidths=[2.35 * inch, 0.75 * inch, 1.45 * inch, 0.95 * inch, 1.35 * inch])
    tbl8.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 11.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_CARD]),
        ("BACKGROUND", (0, 4), (-1, 4), colors.HexColor("#DCFCE7")),
        ("FONTNAME", (0, 4), (-1, 4), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.8, C_BORDER),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    tw8, th8 = tbl8.wrap(7.0 * inch, 3.2 * inch)
    tbl8.drawOn(c, 0.55 * inch, y_top - 0.35 * inch - th8)

    draw_bullets(c, [
        "<b>Erros (F9):</b> modelo escolhido pela CV capta 47,5% das Altas, mas confunde 35,7% das Baixas com Alta.",
        "<b>Filtro operacional:</b> restringir ao <b>Top 20% de confiança</b> elevou o F1 de 0,335 → <b>0,374</b> (superando RSI 0,352 e CVD 0,331)."
    ], 0.55 * inch, y_top - 0.65 * inch - th8, 6.85 * inch, font_size=13.5, gap=14)

    draw_image_fit(c, "F9_erros_modelo_escolhido.png", 7.65 * inch, 0.72 * inch, 5.15 * inch, y_top - 0.95 * inch)
    c.showPage()

    # ==================================================================
    # SLIDE 9 — CONCLUSAO (1:15)
    # ==================================================================
    y_top = draw_header_footer(
        c, "9 · Conclusão",
        "Sinal real existe, mas 61 dias em regime único limitam o uso a filtro em modo sombra", 9
    )

    draw_card(
        c, 0.55 * inch, 1.05 * inch, 4.0 * inch, y_top - 1.35 * inch,
        "3 Aprendizados Principais",
        "<b>1. Protocolo importa:</b> embaralhar 30 min infla F1 em +5,4 p.p. (0,453 vs. 0,398); Nested CV evitou viés do AG.<br/><br/>"
        "<b>2. Modelos simples/compactos vencem:</b> RF ajustada (0,381) e MLP de 32 neurônios + AG (0,375; Brier 0,647) lideraram no teste.<br/><br/>"
        "<b>3. Valor imediato:</b> triagem revelou Volume Profile, EMA 200 e RSI 4h no topo e expôs 2 coletores travados.",
        accent=C_BLUE
    )
    draw_card(
        c, 4.75 * inch, 1.05 * inch, 3.9 * inch, y_top - 1.35 * inch,
        "Principal Limitação",
        "<b>Deriva de regime (concept drift):</b><br/><br/>A base cobre apenas <b>61 dias</b> de queda contínua (-50%). No split cronológico puro (80% passado → 20% futuro), o F1 caiu para <b>0,259</b>.<br/><br/>Não está pronto para operar capital real sozinho.",
        accent=C_ORANGE
    )
    draw_card(
        c, 8.85 * inch, 1.05 * inch, 3.95 * inch, y_top - 1.35 * inch,
        "Próximos Passos",
        "<b>1. Modo sombra:</b> rodar RF + MLP/AG como semáforo de veto apenas no Top 20% de confiança.<br/><br/>"
        "<b>2. Mais regimes:</b> acumular 6–12 meses com retreinamento deslizante.<br/><br/>"
        "<b>3. Novo alvo:</b> detector de expansão de volatilidade (|ret| &gt; 1%) e <i>Triple Barrier</i> 2:1.",
        accent=C_GREEN
    )
    c.showPage()

    # ==================================================================
    # SLIDE FINAL (0:00)
    # ==================================================================
    c.setFillColor(C_NAVY)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(C_CYAN)
    c.rect(0, 0, 0.28 * inch, H, stroke=0, fill=1)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 36)
    c.drawCentredString(W / 2, H * 0.62, "Obrigado!")

    c.setFont("Helvetica", 18)
    c.setFillColor(colors.HexColor("#7DD3FC"))
    c.drawCentredString(W / 2, H * 0.51, "Perguntas e discussão")

    c.setStrokeColor(C_CYAN)
    c.setLineWidth(2.0)
    c.line(W * 0.30, H * 0.44, W * 0.70, H * 0.44)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(W / 2, H * 0.34, "Wilson Estelito · Engenharia de Controle e Automação · POLI/UPE")
    c.setFont("Helvetica", 13.5)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawCentredString(W / 2, H * 0.26, "Colab (RODAR_BUSCAS = False): colab.research.google.com/github/wilsoneng/disciplina-ia-projeto2-ada/blob/main/P2_ADA_modoFalse.ipynb")
    c.drawCentredString(W / 2, H * 0.20, "Repositório e Dataset (v1): https://github.com/wilsoneng/disciplina-ia-projeto2-ada")
    c.showPage()

    c.save()
    print("Apresentacao PDF gerada com sucesso:", OUT_PDF)


if __name__ == "__main__":
    build_slides()
