"""Gera apresentacao de 9 slides de conteudo + Capa + Slide Final (11 paginas, 16:9 PDF)
no padrao visual editorial claro do V3 (POLI/UPE · Prof. Emmanuel Andrade).

Saida: P2_Estelito_ADA_slides.pdf
"""

import os
import qrcode
import pandas as pd
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle, Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(BASE_DIR, "figuras")
OUT_PDF = os.path.join(BASE_DIR, "P2_Estelito_ADA_slides.pdf")
QR_TMP = os.path.join(BASE_DIR, "qr_colab_tmp.png")

URL_COLAB = "https://colab.research.google.com/github/wilsoneng/disciplina-ia-projeto2-ada/blob/main/P2_ADA.ipynb"
URL_REPO = "github.com/wilsoneng/disciplina-ia-projeto2-ada"

# Registrar fontes DejaVu (suporte completo a acentos e simbolos Unicode)
FONT_SERIF_B = "DejaVuSerif-Bold"
FONT_SANS = "DejaVuSans"
FONT_SANS_B = "DejaVuSans-Bold"
FONT_SANS_I = "DejaVuSans-Oblique"

pdfmetrics.registerFont(TTFont(FONT_SERIF_B, "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont(FONT_SANS, "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont(FONT_SANS_B, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont(FONT_SANS_I, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFontFamily(
    "DejaVuSans", normal=FONT_SANS, bold=FONT_SANS_B, italic=FONT_SANS_I, boldItalic=FONT_SANS_B
)

# Dimensao widescreen 16:9 (13,333 x 7,5 pol.)
W = 13.333 * inch
H = 7.5 * inch

# Paleta V3 (editorial claro de alto contraste)
C_BG = colors.HexColor("#F7FAFC")
C_WHITE = colors.HexColor("#FFFFFF")
C_NAVY = colors.HexColor("#0F1E2E")
C_GREEN = colors.HexColor("#006E5B")
C_TEXT = colors.HexColor("#1E293B")
C_MUTED = colors.HexColor("#475569")
C_BORDER = colors.HexColor("#CBD5E1")
C_ROW_ALT = colors.HexColor("#F8FAFC")
C_RED = colors.HexColor("#D55E00")
C_GRID = colors.HexColor("#EEF2F6")


def draw_tag_spaced(c, x, y, text, color=C_GREEN, size=10.5):
    c.setFillColor(color)
    c.setFont(FONT_SANS_B, size)
    c.drawString(x, y, text.upper(), charSpace=1.6)


def draw_header_footer(c, tag_secao, titulo, num_slide=None):
    c.setFillColor(C_BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    draw_tag_spaced(c, 0.55 * inch, H - 0.50 * inch, tag_secao, C_GREEN, 10.5)

    st_title = ParagraphStyle(
        "tv3", fontName=FONT_SERIF_B, fontSize=23.5, leading=29, textColor=C_NAVY
    )
    p = Paragraph(titulo, st_title)
    _, ph = p.wrap(W - 1.1 * inch, 1.05 * inch)
    p.drawOn(c, 0.55 * inch, H - 0.62 * inch - ph)

    y_top = H - 0.72 * inch - ph

    # Rodape limpo estilo V3
    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS, 10.5)
    c.drawString(0.55 * inch, 0.28 * inch, "Projeto ML Ada Cardano · Inteligência Artificial · POLI/UPE")
    if num_slide is not None:
        c.setFont(FONT_SANS_B, 11)
        c.setFillColor(C_NAVY)
        c.drawRightString(W - 0.55 * inch, 0.28 * inch, f"{num_slide} / 9")

    return y_top


def draw_left_bar_card(c, x, y, w, h, tag, body, bar_color=C_GREEN, tag_size=10, body_size=13.5, title_big=None):
    c.setFillColor(C_WHITE)
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(1.0)
    c.rect(x, y, w, h, stroke=1, fill=1)

    # Barra solida esquerda
    c.setFillColor(bar_color)
    c.rect(x, y, 0.09 * inch, h, stroke=0, fill=1)

    cur_y = y + h - 0.24 * inch
    if tag:
        draw_tag_spaced(c, x + 0.26 * inch, cur_y - 0.08 * inch, tag, bar_color, tag_size)
        cur_y -= 0.26 * inch

    if title_big:
        st_tb = ParagraphStyle("tb", fontName=FONT_SANS_B, fontSize=16, leading=20, textColor=C_NAVY)
        ptb = Paragraph(title_big, st_tb)
        _, ptbh = ptb.wrap(w - 0.48 * inch, h)
        ptb.drawOn(c, x + 0.26 * inch, cur_y - ptbh)
        cur_y -= (ptbh + 0.08 * inch)

    st_b = ParagraphStyle("bv3", fontName=FONT_SANS, fontSize=body_size, leading=body_size * 1.38, textColor=C_TEXT)
    pb = Paragraph(body, st_b)
    _, pbh = pb.wrap(w - 0.48 * inch, max(0.3 * inch, cur_y - y - 0.12 * inch))
    pb.drawOn(c, x + 0.26 * inch, cur_y - pbh)


def draw_top_bar_card(c, x, y, w, h, tag, headline, body, bar_color=C_NAVY, tag_color=None, headline_size=16, body_size=13):
    c.setFillColor(C_WHITE)
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(1.0)
    c.rect(x, y, w, h, stroke=1, fill=1)

    # Barra solida no topo
    c.setFillColor(bar_color)
    c.rect(x, y + h - 0.07 * inch, w, 0.07 * inch, stroke=0, fill=1)

    cur_y = y + h - 0.28 * inch
    t_col = tag_color if tag_color else (C_GREEN if bar_color == C_GREEN else C_MUTED)
    draw_tag_spaced(c, x + 0.22 * inch, cur_y - 0.08 * inch, tag, t_col, 9.5)
    cur_y -= 0.28 * inch

    if headline:
        st_h = ParagraphStyle("th", fontName=FONT_SANS_B, fontSize=headline_size, leading=headline_size * 1.25, textColor=C_NAVY)
        ph = Paragraph(headline, st_h)
        _, phh = ph.wrap(w - 0.44 * inch, h)
        ph.drawOn(c, x + 0.22 * inch, cur_y - phh)
        cur_y -= (phh + 0.10 * inch)

    st_b = ParagraphStyle("tb2", fontName=FONT_SANS, fontSize=body_size, leading=body_size * 1.38, textColor=C_TEXT)
    pb = Paragraph(body, st_b)
    _, pbh = pb.wrap(w - 0.44 * inch, max(0.3 * inch, cur_y - y - 0.12 * inch))
    pb.drawOn(c, x + 0.22 * inch, cur_y - pbh)


def draw_image_box(c, img_name, x, y, w, h):
    # Caixa branca retangular estilo V3
    c.setFillColor(C_WHITE)
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(1.0)
    c.rect(x, y, w, h, stroke=1, fill=1)

    path = os.path.join(FIG_DIR, img_name)
    im = Image.open(path)
    iw, ih = im.size
    pad = 0.10 * inch
    avail_w = w - 2 * pad
    avail_h = h - 2 * pad
    ratio = min(avail_w / iw, avail_h / ih)
    dw, dh = iw * ratio, ih * ratio
    ox = x + (w - dw) / 2.0
    oy = y + (h - dh) / 2.0
    c.drawImage(path, ox, oy, width=dw, height=dh, preserveAspectRatio=True, mask="auto")


def build_slides():
    # Gerar QR Code temporario para o slide final
    qr = qrcode.QRCode(box_size=8, border=1)
    qr.add_data(URL_COLAB)
    qr.make(fit=True)
    img_qr = qr.make_image(fill_color="#0F1E2E", back_color="white")
    img_qr.save(QR_TMP)

    c = canvas.Canvas(OUT_PDF, pagesize=(W, H))
    c.setTitle("Projeto ML Ada Cardano - IA - Classificacao Direcional ADA/USDT")

    # ==================================================================
    # CAPA (Estilo V3 + Velas Reais ADA/USDT)
    # ==================================================================
    c.setFillColor(C_BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    draw_tag_spaced(c, 0.55 * inch, H - 0.72 * inch, "UNIVERSIDADE DE PERNAMBUCO · ESCOLA POLITÉCNICA (POLI/UPE)", C_GREEN, 11.5)

    # Caixa central branca com barra lateral verde
    bx, by, bw, bh = 0.55 * inch, 1.55 * inch, W - 1.1 * inch, 4.75 * inch
    c.setFillColor(C_WHITE)
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(1.0)
    c.rect(bx, by, bw, bh, stroke=1, fill=1)
    c.setFillColor(C_GREEN)
    c.rect(bx, by, 0.12 * inch, bh, stroke=0, fill=1)

    # Painel de velas reais da ADA a direita dentro da caixa
    gx, gy, gw, gh = bx + bw - 4.05 * inch, by + 0.35 * inch, 3.70 * inch, bh - 0.70 * inch
    c.setFillColor(colors.HexColor("#FBFDFF"))
    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.setLineWidth(0.8)
    c.rect(gx, gy, gw, gh, stroke=1, fill=1)

    c.setStrokeColor(C_GRID)
    c.setLineWidth(0.6)
    for k in range(1, 5):
        yy = gy + k * (gh / 5.0)
        c.line(gx, yy, gx + gw, yy)
    for k in range(1, 6):
        xx = gx + k * (gw / 6.0)
        c.line(xx, gy, xx, gy + gh)

    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS_B, 8.5)
    c.drawString(gx + 0.16 * inch, gy + gh - 0.24 * inch, "ADA/USDT · 1H (SÉRIE REAL)", charSpace=1.0)

    df_cap = pd.read_csv(os.path.join(BASE_DIR, "data", "ada_snapshots_v1.csv")).dropna(
        subset=["open_1h", "high_1h", "low_1h", "close_1h"]
    ).tail(26).reset_index(drop=True)
    p_min = float(df_cap["low_1h"].min()) * 0.996
    p_max = float(df_cap["high_1h"].max()) * 1.004
    pad_x = 0.18 * inch
    pad_y_bot, pad_y_top = 0.25 * inch, 0.42 * inch
    plot_w = gw - 2 * pad_x
    plot_h = gh - pad_y_bot - pad_y_top
    step = plot_w / len(df_cap)
    cw_bar = step * 0.58

    def py_cap(val):
        return gy + pad_y_bot + (val - p_min) / (p_max - p_min) * plot_h

    ema_pts = []
    for idx_r, row_r in df_cap.iterrows():
        cx = gx + pad_x + (idx_r + 0.5) * step
        o, h, l, cl = float(row_r["open_1h"]), float(row_r["high_1h"]), float(row_r["low_1h"]), float(row_r["close_1h"])
        cor_v = C_GREEN if cl >= o else C_RED
        c.setStrokeColor(cor_v)
        c.setFillColor(cor_v)
        c.setLineWidth(1.3)
        c.line(cx, py_cap(l), cx, py_cap(h))
        y_bot_c = min(py_cap(o), py_cap(cl))
        y_top_c = max(py_cap(o), py_cap(cl))
        c.rect(cx - cw_bar / 2.0, y_bot_c, cw_bar, max(2.0, y_top_c - y_bot_c), stroke=0, fill=1)
        ema_pts.append((cx, py_cap(float(row_r["ema9_1h"])) if pd.notna(row_r["ema9_1h"]) else py_cap(cl)))

    c.setStrokeColor(C_NAVY)
    c.setLineWidth(1.6)
    p_path = c.beginPath()
    p_path.moveTo(ema_pts[0][0], ema_pts[0][1])
    for xpt, ypt in ema_pts[1:]:
        p_path.lineTo(xpt, ypt)
    c.drawPath(p_path, stroke=1, fill=0)

    # Textos a esquerda com respiro confortavel do painel
    text_w = bw - 4.75 * inch
    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS_B, 12.5)
    c.drawString(bx + 0.40 * inch, by + bh - 0.58 * inch, "Inteligência Artificial · Prof. Emmanuel Andrade · Projeto ML Ada Cardano (2026.2)")

    st_cap = ParagraphStyle("capv3", fontName=FONT_SERIF_B, fontSize=26.5, leading=33.5, textColor=C_NAVY)
    p_cap = Paragraph(
        "Comparação de Modelos Supervisionados, PCA e Algoritmo Genético na Classificação Direcional da Cardano (ADA/USDT)",
        st_cap
    )
    _, ph = p_cap.wrap(text_w, 2.8 * inch)
    p_cap.drawOn(c, bx + 0.40 * inch, by + bh - 1.05 * inch - ph)

    st_sub = ParagraphStyle("subv3", fontName=FONT_SANS, fontSize=13, leading=19, textColor=C_MUTED)
    p_sub = Paragraph(
        "Classificação Supervisionada de Curto Prazo (2h) e Redução de Dimensionalidade · Dataset: ada_snapshots_v1.csv (2.417 instâncias reais)",
        st_sub
    )
    _, sh = p_sub.wrap(text_w, 1.0 * inch)
    p_sub.drawOn(c, bx + 0.40 * inch, by + 0.46 * inch)

    c.setFillColor(C_NAVY)
    c.setFont(FONT_SANS_B, 14)
    c.drawString(0.55 * inch, 0.82 * inch, "Autor: Wilson Estelito")
    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS, 13.5)
    c.drawRightString(W - 0.55 * inch, 0.82 * inch, "Recife, PE · Dezembro de 2026")
    c.showPage()

    # ==================================================================
    # SLIDE 1 — APRESENTACAO (Estilo slide-02.jpg V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "APRESENTAÇÃO",
        "Random Forest e MLP+AG superam o baseline na direção de 2h da ADA/USDT", 1
    )
    draw_left_bar_card(
        c, 0.55 * inch, 3.88 * inch, W - 1.1 * inch, y_top - 4.08 * inch,
        tag="PERGUNTA-GUIA DO PROJETO",
        body="Para prever o regime direcional de 2 horas da Cardano (ADA/USDT) sem vazamento temporal, qual modelo (<b>Regressão Logística</b>, <b>Random Forest</b> ou <b>MLP</b>) entrega o melhor <b>F1-macro</b>, com quais hiperparâmetros e qual o impacto de <b>PCA</b> versus <b>Algoritmo Genético</b>?",
        bar_color=C_GREEN, tag_size=10.5, body_size=15.5
    )

    cw = (W - 1.1 * inch - 0.50 * inch) / 3.0
    draw_top_bar_card(
        c, 0.55 * inch, 0.82 * inch, cw, 2.75 * inch,
        tag="PROBLEMA REAL", headline="Filtro em daytrade curto",
        body="Classificar Baixa (&lt; -0,5%), Neutro e Alta (&gt; +0,5%) em t + 2h a partir de indicadores de mercado.",
        bar_color=C_NAVY, tag_color=C_MUTED, headline_size=16, body_size=13.5
    )
    draw_top_bar_card(
        c, 0.55 * inch + cw + 0.25 * inch, 0.82 * inch, cw, 2.75 * inch,
        tag="ABORDAGEM", headline="3 famílias + PCA / AG",
        body="Regressão Logística, Random Forest e MLP comparadas com PCA e Algoritmo Genético (Nested CV).",
        bar_color=C_NAVY, tag_color=C_MUTED, headline_size=16, body_size=13.5
    )
    draw_top_bar_card(
        c, 0.55 * inch + 2 * (cw + 0.25 * inch), 0.82 * inch, cw, 2.75 * inch,
        tag="ENTREGA NO TESTE", headline="F1 = 0,381 (RF) / 0,375 (MLP+AG)",
        body="Todos batem o Dummy (0,227); filtro Top 20% atinge F1 = 0,374, superando regras de RSI e CVD.",
        bar_color=C_GREEN, tag_color=C_GREEN, headline_size=15.5, body_size=13.5
    )
    c.showPage()

    # ==================================================================
    # SLIDE 2 — CONTEXTO E DATASET (Estilo slide-03.jpg V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "CONTEXTO E DATASET",
        "Base própria de 2.417 snapshots reais da ADA com alvo em 3 classes (2h)", 2
    )
    lw = 3.95 * inch
    gap_y = 0.20 * inch
    ch = (y_top - 0.82 * inch - 0.15 * inch - 2 * gap_y) / 3.0
    y_start = y_top - 0.15 * inch - ch

    draw_left_bar_card(
        c, 0.55 * inch, y_start, lw, ch,
        tag="USO REAL", body="Apoiar o operador (Fazza V4) como semáforo de veto em daytrade curto (2h).",
        bar_color=C_GREEN, tag_size=10, body_size=13.5
    )
    draw_left_bar_card(
        c, 0.55 * inch, y_start - ch - gap_y, lw, ch,
        tag="FONTE (APIS PÚBLICAS)", body="Binance, BingX e Coinalyze (out.–dez./2026), congelado em CSV público no GitHub.",
        bar_color=C_NAVY, tag_size=10, body_size=13.5
    )
    draw_left_bar_card(
        c, 0.55 * inch, y_start - 2 * (ch + gap_y), lw, ch,
        tag="DADOS E ALVO", body="2.417 instâncias (30 min); 101 colunas (139 pós-OHE); alvo: Neutro 46,1%, Baixa 28,9%, Alta 25,1%.",
        bar_color=C_NAVY, tag_size=10, body_size=13.5
    )

    draw_image_box(c, "F1_distribuicao_alvo.png", 0.55 * inch + lw + 0.30 * inch, 0.80 * inch, W - 1.1 * inch - lw - 0.30 * inch, y_top - 0.95 * inch)
    c.showPage()

    # ==================================================================
    # SLIDE 3 — ANALISE EXPLORATORIA (Estilo slide V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "ANÁLISE EXPLORATÓRIA (SOMENTE TREINO)",
        "Queda de 50% do preço e 23 pares colineares definiram escala relativa e PCA", 3
    )
    lw = 4.35 * inch
    ch = (y_top - 0.82 * inch - 0.15 * inch - 2 * gap_y) / 3.0
    y_start = y_top - 0.15 * inch - ch

    draw_left_bar_card(
        c, 0.55 * inch, y_start, lw, ch,
        tag="ACHADO 1 · PREÇO ABSOLUTO", body="Queda contínua (~0,28 → ~0,14 USDT): níveis em USD viraram distâncias % a close_1h para não decorar a data.",
        bar_color=C_GREEN, tag_size=10, body_size=12.8
    )
    draw_left_bar_card(
        c, 0.55 * inch, y_start - ch - gap_y, lw, ch,
        tag="ACHADO 2 · COLINEARIDADE", body="8 constantes/nulas, 5 cópias exatas e 23 pares com |ρ| ≥ 0,80 (RSI Binance vs. BingX = 0,999) motivam PCA e AG.",
        bar_color=C_NAVY, tag_size=10, body_size=12.8
    )
    draw_left_bar_card(
        c, 0.55 * inch, y_start - 2 * (ch + gap_y), lw, ch,
        tag="ACHADO 3 · FALTANTES E EXTREMOS", body="Ausência de zonas BSL (27%) e SSL (40%) virou sinal via add_indicator=True; extremos limitados no treino.",
        bar_color=C_NAVY, tag_size=10, body_size=12.8
    )

    draw_image_box(c, "F2a_correlacao.png", 0.55 * inch + lw + 0.30 * inch, 0.78 * inch, W - 1.1 * inch - lw - 0.30 * inch, y_top - 0.92 * inch)
    c.showPage()

    # ==================================================================
    # SLIDE 4 — METODOLOGIA: PIPELINE (Estilo slide-05.jpg V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "METODOLOGIA · PIPELINE",
        "Split por dia UTC + embargo de 2h evitou +5,4 p.p. de vazamento temporal", 4
    )
    draw_image_box(c, "F3_pipeline.png", 0.55 * inch, 2.95 * inch, W - 1.1 * inch, y_top - 3.12 * inch)

    bw4 = (W - 1.1 * inch - 0.30 * inch) / 2.0
    draw_left_bar_card(
        c, 0.55 * inch, 0.80 * inch, bw4, 1.92 * inch,
        tag="DIVISÃO E PIPELINE SEM VAZAMENTO",
        body="Split 80/20 por dia UTC (1.860 treino / 500 teste) com embargo de 2h nas fronteiras. CV StratifiedGroupKFold (5 dobras, seed 42) sobre todo o Pipeline.",
        bar_color=C_NAVY, tag_size=10, body_size=13.2
    )
    draw_left_bar_card(
        c, 0.55 * inch + bw4 + 0.30 * inch, 0.80 * inch, bw4, 1.92 * inch,
        tag="ENGENHARIA DE ATRIBUTOS (9 NOVOS)",
        body="Hora cíclica, razão de book, spread DI, candle e deltas de 30m geraram Δ médio = -0,005 na CV → mantida a base estacionarizada (139 colunas).",
        bar_color=C_GREEN, tag_size=10, body_size=13.2
    )
    c.showPage()

    # ==================================================================
    # SLIDE 5 — METODOLOGIA: MODELOS E BUSCA (Estilo slide-06.jpg V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "METODOLOGIA · MODELOS E BUSCA",
        "Três famílias dos editais ajustadas por Grid e Random Search sobre o pipeline", 5
    )

    dados_t5 = [
        ["Modelo (Família)", "Busca (CV 5-fold)", "Hiperparâmetros Ótimos", "Tempo", "F1-macro CV"],
        ["Dummy (Baseline)", "Classe freq. (piso)", "strategy = most_frequent", "< 0,3 s", "0,206 ± 0,015"],
        ["Regressão Logística", "GridSearch (44)", "C = 0,1; penalty = L1; balanced", "101,7 s", "0,396 ± 0,046"],
        ["Random Forest (Árvores)", "RandomSearch (30)", "n = 200; feat = 0,2; leaf = 5", "223,6 s", "0,392 ± 0,037"],
        ["MLP (Rede Neural P1)", "RandomSearch (30)", "camadas = (32,); tanh; α = 2,7e-4", "58,0 s", "0,389 ± 0,026"],
    ]
    tbl5 = Table(dados_t5, colWidths=[2.95 * inch, 2.05 * inch, 3.60 * inch, 1.15 * inch, 2.48 * inch])
    tbl5.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_SANS_B),
        ("FONTNAME", (0, 1), (-1, -1), FONT_SANS),
        ("FONTNAME", (0, 2), (0, 4), FONT_SANS_B),
        ("TEXTCOLOR", (0, 1), (-1, 1), C_MUTED),
        ("TEXTCOLOR", (0, 2), (0, 2), C_GREEN),
        ("TEXTCOLOR", (4, 2), (4, 2), C_GREEN),
        ("FONTNAME", (4, 2), (4, 2), FONT_SANS_B),
        ("FONTSIZE", (0, 0), (-1, -1), 13.5),
        ("BACKGROUND", (0, 1), (-1, 1), C_WHITE),
        ("BACKGROUND", (0, 2), (-1, 2), C_ROW_ALT),
        ("BACKGROUND", (0, 3), (-1, 3), C_WHITE),
        ("BACKGROUND", (0, 4), (-1, 4), C_ROW_ALT),
        ("GRID", (0, 0), (-1, -1), 0.75, C_BORDER),
        ("ALIGN", (3, 0), (4, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 13),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
    ]))
    _, th5 = tbl5.wrap(W - 1.1 * inch, 4.2 * inch)
    tbl5.drawOn(c, 0.55 * inch, y_top - 0.35 * inch - th5)

    draw_left_bar_card(
        c, 0.55 * inch, 0.85 * inch, W - 1.1 * inch, 1.38 * inch,
        tag="CHECAGEM DE BORDAS E REDUÇÕES",
        body="<b>Zero alertas de borda</b> após ampliar <i>min_samples_leaf</i> da Random Forest para [2, 50]. Reduções avaliadas: <b>PCA</b> (95% = 49 comp. e 80% = 25 comp.) e <b>Algoritmo Genético</b> (Trilha B do P1, 5.000 avaliações) sob <b>Nested CV</b>.",
        bar_color=C_GREEN, tag_size=10, body_size=13.2
    )
    c.showPage()

    # ==================================================================
    # SLIDE 6 — RESULTADOS: AJUSTE (Estilo V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "RESULTADOS · AJUSTE DE HIPERPARÂMETROS",
        "Ajuste elevou os três modelos acima do baseline, com ótimo claro em C = 0,1", 6
    )
    fw6 = (W - 1.1 * inch - 0.28 * inch) / 2.0
    draw_image_box(c, "F4_antes_depois_ajuste.png", 0.55 * inch, 2.35 * inch, fw6, y_top - 2.52 * inch)
    draw_image_box(c, "F5_sensibilidade_hiperparametro.png", 0.55 * inch + fw6 + 0.28 * inch, 2.35 * inch, fw6, y_top - 2.52 * inch)

    draw_left_bar_card(
        c, 0.55 * inch, 0.78 * inch, fw6, 1.38 * inch,
        tag="GANHOS NA VALIDAÇÃO (F4)",
        body="LogReg +0,030 (0,396 ± 0,046 com L1), MLP +0,027 (0,389 ± 0,026, rede enxuta de 32 neurônios tanh) e RF +0,003 (0,392 ± 0,037).",
        bar_color=C_GREEN, tag_size=10, body_size=12.5
    )
    draw_left_bar_card(
        c, 0.55 * inch + fw6 + 0.28 * inch, 0.78 * inch, fw6, 1.38 * inch,
        tag="VIÉS–VARIÂNCIA EM C (F5)",
        body="C ≤ 0,01 subajusta; C = 0,1 maximiza a CV (0,396); acima de 1,0 o treino sobe a 0,55 e a validação cai para ~0,37.",
        bar_color=C_NAVY, tag_size=10, body_size=12.5
    )
    c.showPage()

    # ==================================================================
    # SLIDE 7 — RESULTADOS: REDUCAO DE DIMENSIONALIDADE (Estilo V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "RESULTADOS · REDUÇÃO DE DIMENSIONALIDADE",
        "AG cortou 58% dos atributos e acelerou LogReg em 4× e MLP em 2×; PCA piorou RF", 7
    )
    draw_image_box(c, "F6_pca_variancia.png", 0.55 * inch, 2.35 * inch, 5.45 * inch, y_top - 2.52 * inch)
    draw_image_box(c, "F8_com_sem_reducao.png", 6.25 * inch, 2.35 * inch, W - 0.55 * inch - 6.25 * inch, y_top - 2.52 * inch)

    draw_left_bar_card(
        c, 0.55 * inch, 0.78 * inch, 5.45 * inch, 1.38 * inch,
        tag="PCA (49 E 25 COMPONENTES)",
        body="Manteve LogReg na CV (0,395 ± 0,021), mas derrubou RF no teste (0,381 → 0,321) ao misturar eixos originais.",
        bar_color=C_NAVY, tag_size=10, body_size=12.5
    )
    draw_left_bar_card(
        c, 6.25 * inch, 0.78 * inch, W - 0.55 * inch - 6.25 * inch, 1.38 * inch,
        tag="ALGORITMO GENÉTICO (NESTED CV · 59 ATRIB.)",
        body="Liderou a CV na LogReg (0,398 ± 0,021; 4× mais rápida) e fez a MLP saltar no teste (0,349 → 0,375; Brier 0,647).",
        bar_color=C_GREEN, tag_size=10, body_size=12.5
    )
    c.showPage()

    # ==================================================================
    # SLIDE 8 — RESULTADOS: AVALIACAO FINAL NO TESTE (Estilo slide-09.jpg V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "RESULTADOS · AVALIAÇÃO FINAL NO TESTE (N = 500)",
        "Random Forest entrega F1 = 0,381 (AUC 0,557) e MLP+AG tem melhor calibração", 8
    )

    dados_t8 = [
        ["Configuração no Teste", "Atrib.", "F1 CV (5-fold)", "F1 Teste", "AUC / Brier"],
        ["Dummy (Baseline)", "139", "0,206 ± 0,015", "0,227", "0,500 / 0,964"],
        ["LogReg + AG ★ (Escolhida CV)", "59", "0,398 ± 0,021", "0,335", "0,548 / 0,685"],
        ["MLP + AG", "59", "0,377 ± 0,035", "0,375", "0,543 / 0,647"],
        ["Random Forest ajustada", "139", "0,392 ± 0,037", "0,381", "0,557 / 0,661"],
    ]
    tbl8 = Table(dados_t8, colWidths=[3.45 * inch, 1.05 * inch, 2.55 * inch, 1.65 * inch, 3.53 * inch])
    tbl8.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_SANS_B),
        ("FONTNAME", (0, 1), (-1, -1), FONT_SANS),
        ("TEXTCOLOR", (0, 1), (-1, 1), C_MUTED),
        ("FONTNAME", (0, 4), (-1, 4), FONT_SANS_B),
        ("TEXTCOLOR", (0, 4), (-1, 4), C_GREEN),
        ("FONTSIZE", (0, 0), (-1, -1), 12.5),
        ("BACKGROUND", (0, 1), (-1, 1), C_WHITE),
        ("BACKGROUND", (0, 2), (-1, 2), C_ROW_ALT),
        ("BACKGROUND", (0, 3), (-1, 3), C_WHITE),
        ("BACKGROUND", (0, 4), (-1, 4), C_ROW_ALT),
        ("GRID", (0, 0), (-1, -1), 0.75, C_BORDER),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    _, th8 = tbl8.wrap(W - 1.1 * inch, 2.4 * inch)
    tbl8.drawOn(c, 0.55 * inch, y_top - 0.18 * inch - th8)

    y_bot_area = 0.78 * inch
    h_bot = y_top - 0.34 * inch - th8 - y_bot_area
    draw_image_box(c, "F9_erros_modelo_escolhido.png", 0.55 * inch, y_bot_area, 4.25 * inch, h_bot)
    draw_image_box(c, "F11_calibracao_e_filtro.png", 4.98 * inch, y_bot_area, 4.25 * inch, h_bot)

    draw_left_bar_card(
        c, 9.40 * inch, y_bot_area, W - 0.55 * inch - 9.40 * inch, h_bot,
        tag="ESCOLHA, ERROS E FILTRO",
        body="<b>CV vs. Teste:</b> LogReg+AG venceu na CV (0,398), mas RF (0,381) e MLP+AG (0,375; Brier 0,647) foram melhores no teste.<br/><br/><b>Erros (F9):</b> capta 47,5% das Altas, mas confunde 35,7% das Baixas.<br/><br/><b>Uso prático (F11):</b> Top 20% sobe F1 para <b>0,374</b> (supera RSI 0,352).",
        bar_color=C_GREEN, tag_size=9.5, body_size=11.5
    )
    c.showPage()

    # ==================================================================
    # SLIDE 9 — CONCLUSAO (Estilo slide-10.jpg V3)
    # ==================================================================
    y_top = draw_header_footer(
        c, "CONCLUSÃO",
        "Sinal real existe, mas 61 dias em regime único limitam o uso a filtro auxiliar", 9
    )
    lw9 = 6.75 * inch
    rw9 = W - 1.1 * inch - lw9 - 0.30 * inch
    rx9 = 0.55 * inch + lw9 + 0.30 * inch

    g9 = 0.18 * inch
    h9_l = (y_top - 0.80 * inch - 0.15 * inch - 2 * g9) / 3.0
    y9_l = y_top - 0.15 * inch - h9_l

    draw_left_bar_card(
        c, 0.55 * inch, y9_l, lw9, h9_l,
        tag="APRENDIZADO 1 · PROTOCOLO E VAZAMENTO",
        body="Embaralhar snapshots de 30 min infla o F1 em +5,4 p.p. (0,453 vs. 0,398); o Nested CV impediu viés de seleção no Algoritmo Genético.",
        bar_color=C_GREEN, tag_size=10, body_size=13.5
    )
    draw_left_bar_card(
        c, 0.55 * inch, y9_l - h9_l - g9, lw9, h9_l,
        tag="APRENDIZADO 2 · MODELOS E REDUÇÃO",
        body="Random Forest ajustada (0,381) e MLP enxuta de 32 neurônios + AG (0,375; Brier 0,647; treino 2× mais rápido) lideraram no conjunto de teste.",
        bar_color=C_GREEN, tag_size=10, body_size=13.5
    )
    draw_left_bar_card(
        c, 0.55 * inch, y9_l - 2 * (h9_l + g9), lw9, h9_l,
        tag="APRENDIZADO 3 · TRIAGEM DO PAINEL",
        body="Volume Profile (VAL/VAH/POC), EMA 200 e RSI 4h dominaram a importância; auditoria expôs coletores travados (Fear & Greed e Fibonacci).",
        bar_color=C_GREEN, tag_size=10, body_size=13.5
    )

    h9_r = (y_top - 0.80 * inch - 0.15 * inch - g9) / 2.0
    y9_r = y_top - 0.15 * inch - h9_r

    draw_top_bar_card(
        c, rx9, y9_r, rw9, h9_r,
        tag="LIMITAÇÃO PRINCIPAL", headline="Deriva de regime (concept drift)",
        body="Os 61 dias cobrem apenas queda contínua (-50%). No split cronológico puro (80% passado → 20% futuro), o F1 caiu para <b>0,259</b>. Não opera capital real sozinho.",
        bar_color=C_NAVY, tag_color=C_MUTED, headline_size=16, body_size=13
    )
    draw_top_bar_card(
        c, rx9, y9_r - h9_r - g9, rw9, h9_r,
        tag="PRÓXIMO PASSO", headline="Modo sombra, +dados e novo alvo",
        body="Rodar em modo sombra no Top 20% de confiança, acumular 6–12 meses e testar detector de expansão de volatilidade (|ret| &gt; 1%) e <i>Triple Barrier</i> 2:1.",
        bar_color=C_GREEN, tag_color=C_GREEN, headline_size=16, body_size=13
    )
    c.showPage()

    # ==================================================================
    # SLIDE FINAL (Estilo slide-11.jpg V3 com QR Code)
    # ==================================================================
    c.setFillColor(C_BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    draw_tag_spaced(c, 0.55 * inch, H - 0.72 * inch, "PROJETO ML ADA CARDANO · INTELIGÊNCIA ARTIFICIAL · POLI/UPE", C_GREEN, 11.5)

    # Cartao Obrigado
    bx1, by1, bw1, bh1 = 0.55 * inch, 4.10 * inch, W - 1.1 * inch, 2.25 * inch
    c.setFillColor(C_WHITE)
    c.setStrokeColor(C_BORDER)
    c.rect(bx1, by1, bw1, bh1, stroke=1, fill=1)
    c.setFillColor(C_GREEN)
    c.rect(bx1, by1, 0.12 * inch, bh1, stroke=0, fill=1)

    c.setFillColor(C_NAVY)
    c.setFont(FONT_SERIF_B, 38)
    c.drawString(bx1 + 0.42 * inch, by1 + bh1 - 0.95 * inch, "Obrigado!")
    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS, 18)
    c.drawString(bx1 + 0.42 * inch, by1 + 0.55 * inch, "Código e Resultados Reproduzíveis (RODAR_BUSCAS = False)")

    # Cartao Links + QR Code
    bx2, by2, bw2, bh2 = 0.55 * inch, 1.48 * inch, W - 1.1 * inch, 2.32 * inch
    c.setFillColor(C_WHITE)
    c.setStrokeColor(C_BORDER)
    c.rect(bx2, by2, bw2, bh2, stroke=1, fill=1)

    draw_tag_spaced(c, bx2 + 0.35 * inch, by2 + bh2 - 0.45 * inch, "NOTEBOOK NO GOOGLE COLAB (LINK PÚBLICO)", C_GREEN, 10.5)
    c.setFillColor(C_NAVY)
    c.setFont(FONT_SANS, 12.5)
    c.drawString(bx2 + 0.35 * inch, by2 + bh2 - 0.80 * inch, URL_COLAB)

    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS, 13.5)
    c.drawString(bx2 + 0.35 * inch, by2 + 0.65 * inch, f"REPOSITÓRIO GITHUB (DATASET V1 E CSVS):  {URL_REPO}")

    # QR Code a direita
    qr_size = 1.62 * inch
    qr_x = bx2 + bw2 - qr_size - 0.42 * inch
    qr_y = by2 + 0.48 * inch
    c.drawImage(QR_TMP, qr_x, qr_y, width=qr_size, height=qr_size)
    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS_B, 9.5)
    c.drawCentredString(qr_x + qr_size / 2, by2 + 0.24 * inch, "Escaneie para abrir o Colab")

    # Rodape final
    c.setFillColor(C_NAVY)
    c.setFont(FONT_SANS_B, 14)
    c.drawString(0.55 * inch, 0.72 * inch, "Autor: Wilson Estelito")
    c.setFillColor(C_MUTED)
    c.setFont(FONT_SANS, 13.5)
    c.drawRightString(W - 0.55 * inch, 0.72 * inch, "Prof. Emmanuel Andrade · 2026.2")
    c.showPage()

    c.save()
    if os.path.exists(QR_TMP):
        os.remove(QR_TMP)
    print("Apresentacao PDF no padrao V3 gerada com sucesso:", OUT_PDF)


if __name__ == "__main__":
    build_slides()
