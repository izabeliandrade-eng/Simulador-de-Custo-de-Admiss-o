"""Relatorio PDF da simulacao no padrao visual do HUB Betel (reportlab).
Aceita dados vindos do motor ou do historico (JSON)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0f1d8a")
NAVY2 = colors.HexColor("#2b35a8")
INK = colors.HexColor("#16206b")
MUTED = colors.HexColor("#6b7394")
LINE = colors.HexColor("#e6e9f2")
HEAD_BG = colors.HexColor("#f3f5fc")
HEAD_TX = colors.HexColor("#5b66c4")
BAND = colors.HexColor("#f8f9fe")
TONES = {  # (fundo, borda, cor do numero)
    "": (colors.white, LINE, colors.HexColor("#3a4fd0")),
    "red": (colors.HexColor("#fff5f5"), colors.HexColor("#f5cccc"), colors.HexColor("#b21f4d")),
    "amber": (colors.HexColor("#fffaf0"), colors.HexColor("#f1dfb2"), colors.HexColor("#b45309")),
    "green": (colors.white, LINE, colors.HexColor("#15803d")),
}
W = A4[0] - 30 * mm  # largura util


def _d(v) -> Decimal:
    return Decimal(str(v))


def brl(v) -> str:
    try:
        return "R$ " + f"{_d(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "-"


def pct(v) -> str:
    try:
        return f"{_d(v) * 100:.2f}%".replace(".", ",")
    except Exception:
        return ""


def _pc(v, total) -> str:
    return (f"{_d(v) / _d(total) * 100:.2f}%".replace(".", ",")) if _d(total) else "0,00%"


def _pagina(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 24 * mm, w, 24 * mm, stroke=0, fill=1)
    canvas.setFillColor(NAVY2)
    canvas.rect(w * 0.55, h - 24 * mm, w * 0.45, 24 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 20)
    canvas.drawString(15 * mm, h - 13 * mm, "Betel")
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#b9c0f0"))
    canvas.drawString(15 * mm, h - 18 * mm, "_Contabilidade")
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawString(52 * mm, h - 16 * mm, "H U B   I N T E R N O")
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawRightString(w - 15 * mm, h - 13 * mm, "Simulador de Custo de Admissao")
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#d5dbfb"))
    canvas.drawRightString(w - 15 * mm, h - 18 * mm, getattr(doc, "_emitido", ""))
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(15 * mm, 8 * mm, "Estimativa gerencial - nao substitui o calculo de folha de pagamento.")
    canvas.drawRightString(w - 15 * mm, 8 * mm, f"Pagina {doc.page}")
    canvas.restoreState()


def gerar_pdf(empresa: dict, entrada: dict, par: dict, res: dict, usuario: str = "") -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=31 * mm, bottomMargin=16 * mm,
                            title="Simulacao de custo de admissao")
    doc._emitido = f"Emitido em {datetime.now():%d/%m/%Y %H:%M}" + (f" por {usuario}" if usuario else "")

    h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12, textColor=NAVY, spaceBefore=12, spaceAfter=6)
    n = ParagraphStyle("n", fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=INK)
    sm = ParagraphStyle("sm", parent=n, fontSize=7.5, leading=9.5, textColor=MUTED)
    title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=NAVY, spaceAfter=2)
    sub = ParagraphStyle("s", fontName="Helvetica", fontSize=9.5, textColor=MUTED, spaceAfter=8)

    def tabela(data, widths, head=True, right_cols=(), bold_rows=(), total_row=None):
        t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
        st = [("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("TEXTCOLOR", (0, 0), (-1, -1), INK),
              ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
              ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("ROUNDEDCORNERS", [6, 6, 6, 6])]
        if head:
            st += [("BACKGROUND", (0, 0), (-1, 0), HEAD_BG), ("TEXTCOLOR", (0, 0), (-1, 0), HEAD_TX),
                   ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, 0), 7.5)]
        else:
            st += [("TEXTCOLOR", (0, 0), (0, -1), MUTED)]
        for c in right_cols:
            st.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
        for r in bold_rows:
            st += [("FONTNAME", (0, r), (-1, r), "Helvetica-Bold"), ("BACKGROUND", (0, r), (-1, r), HEAD_BG), ("TEXTCOLOR", (0, r), (-1, r), NAVY)]
        if total_row is not None:
            st += [("FONTNAME", (0, total_row), (-1, total_row), "Helvetica-Bold"), ("BACKGROUND", (0, total_row), (-1, total_row), HEAD_BG),
                   ("TEXTCOLOR", (0, total_row), (-1, total_row), NAVY)]
        t.setStyle(TableStyle(st))
        return t

    def cards(itens):
        """itens: (valor, rotulo, tom, extra)"""
        k = len(itens)
        gap = 4 * mm
        cw = (W - gap * (k - 1)) / k
        cells, widths = [], []
        for i, (v, l, tom, x) in enumerate(itens):
            bg, bd, nc = TONES[tom]
            vs = ParagraphStyle("v", fontName="Helvetica-Bold", fontSize=13, leading=15, textColor=nc)
            ls = ParagraphStyle("l", fontName="Helvetica", fontSize=7.8, leading=9.5, textColor=MUTED)
            xs = ParagraphStyle("x", parent=ls, fontSize=6.8, textColor=colors.HexColor("#9aa1bd"))
            body = [[Paragraph(v, vs)], [Paragraph(l, ls)]] + ([[Paragraph(x, xs)]] if x else [])
            inner = Table(body, colWidths=[cw])
            inner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("BOX", (0, 0), (-1, -1), 0.7, bd),
                                       ("ROUNDEDCORNERS", [8, 8, 8, 8]), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                                       ("TOPPADDING", (0, 0), (0, 0), 8), ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
                                       ("TOPPADDING", (0, 1), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (0, 0), 1)]))
            cells.append(inner); widths.append(cw)
            if i < k - 1:
                cells.append(""); widths.append(gap)
        row = Table([cells], colWidths=widths)
        row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                 ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        return row

    enq = res["enquadramento"]
    S = [Paragraph("Simulacao de Custo de Admissao", title),
         Paragraph(f"{empresa['razao_social']} - CNPJ {empresa['cnpj']}", sub)]

    S.append(cards([
        (brl(res["custo_mensal"]), "Custo mensal estimado", "red", f"{res['relacao_custo_salario']}x o salario bruto"),
        (brl(res["custo_anual"]), "Custo anual (12 meses)", "", ""),
        (f"{res['percentual_encargos_sobre_salario']}%".replace(".", ","), "Encargos + provisoes s/ salario", "amber", ""),
        (brl(res["custo_total_admissao_primeiro_mes"]), "Custo total da admissao", "green",
         f"1o mes ({res['dias_primeiro_mes']}/{res['dias_do_mes']} dias) + pontuais"),
    ]))

    S.append(Paragraph("1. Identificacao da empresa", h))
    S.append(tabela([
        ["Razao social", empresa["razao_social"]], ["Nome fantasia", empresa.get("nome_fantasia") or "-"],
        ["CNPJ", empresa["cnpj"]],
        ["CNAE principal", (lambda t: t if len(t) <= 78 else t[:75] + "...")(f"{empresa.get('cnae_principal')} - {empresa.get('cnae_descricao', '')}")],
        ["Regime / enquadramento previdenciario", enq["regime_descricao"]],
    ], [60 * mm, W - 60 * mm], head=False))

    S.append(Paragraph("2. Identificacao da simulacao", h))
    S.append(tabela([
        ["Data de admissao", str(entrada["data_admissao"])], ["Salario bruto", brl(entrada["salario"])],
        ["Tipo de contrato", entrada.get("tipo_contrato", "")],
        ["Tabelas legais com vigencia desde", f"{par['inicio']} (cadastro atualizado em {par['atualizado_em']})"],
    ], [60 * mm, W - 60 * mm], head=False))

    # ---- demonstrativo completo
    S.append(Paragraph("3. Demonstrativo financeiro (mes cheio)", h))
    rows = [["Descricao", "Base de calculo", "Aliquota", "Valor"]]
    grupos, grupo = [], None
    for l in res["linhas"]:
        if l["grupo"] != grupo:
            grupo = l["grupo"]; grupos.append(len(rows)); rows.append([grupo.upper(), "", "", ""])
        rows.append([l["descricao"], brl(l["base"]) if l["base"] is not None else "",
                     pct(l["aliquota"]) if l["aliquota"] is not None else "", brl(l["valor"])])
    S.append(tabela(rows, [W - 120 * mm, 42 * mm, 28 * mm, 50 * mm], right_cols=(1, 2, 3), bold_rows=grupos))

    # ---- divisao: pago ao funcionario x encargos
    cm = _d(res["custo_mensal"])
    linhas = res["linhas"]

    def soma(fn):
        return sum((_d(l["valor"]) for l in linhas if fn(l)), Decimal(0))

    sal = soma(lambda l: l["grupo"] == "Remuneracao")
    prov_func = soma(lambda l: l["grupo"] == "Provisoes")
    benef = soma(lambda l: l["grupo"] == "Beneficios")
    pago = sal + prov_func + benef

    def enc(nome):
        return soma(lambda l: (l["grupo"] == "Encargos patronais" and l["descricao"] == nome)
                    or (l["grupo"] == "Encargos das provisoes" and l["descricao"].startswith(nome)))

    nomes = ["INSS patronal", "RAT ajustado pelo FAP", "Contribuicoes de terceiros", "FGTS"]
    encargos = sum((enc(a) for a in nomes), Decimal(0))

    S.append(Paragraph("4. Divisao do custo mensal do funcionario", h))
    S.append(cards([
        (brl(pago), "Pago ao funcionario", "", f"{_pc(pago, cm)} do custo mensal"),
        (brl(encargos), "Encargos", "amber", f"{_pc(encargos, cm)} do custo mensal"),
        (brl(cm), "Custo mensal total", "red", "100,00%"),
    ]))
    S.append(Spacer(1, 4 * mm))
    d_rows = [["Componente", "Valor", "% do custo mensal"],
              ["PAGO AO FUNCIONARIO", brl(pago), _pc(pago, cm)],
              ["Salario e adicionais", brl(sal), _pc(sal, cm)],
              ["Ferias, 1/3 constitucional e 13o (provisionados)", brl(prov_func), _pc(prov_func, cm)],
              ["Beneficios", brl(benef), _pc(benef, cm)],
              ["ENCARGOS", brl(encargos), _pc(encargos, cm)]]
    for a in nomes:
        v = enc(a)
        d_rows.append([f"{a} (folha + provisoes)", brl(v), _pc(v, cm)])
    d_rows.append(["CUSTO MENSAL DO FUNCIONARIO", brl(cm), "100,00%"])
    S.append(KeepTogether(tabela(d_rows, [W - 85 * mm, 45 * mm, 40 * mm], right_cols=(1, 2),
                                 bold_rows=(1, 5), total_row=len(d_rows) - 1)))
    S.append(Paragraph(f"Desembolso efetivo mensal (salario + encargos + beneficios, sem provisoes): {brl(res['desembolso_efetivo_mensal'])}. "
                       f"Provisionado e nao desembolsado no mes: {brl(res['total_provisoes'])}.", sm))

    # ---- descontos do empregado (informativo)
    ir = res.get("irrf") or {}
    ig = ir.get("integral")
    S.append(Paragraph("5. Descontos do empregado: INSS e IRRF (informativo, nao e custo da empresa)", h))
    S.append(Paragraph("INSS e IRRF sao retidos da remuneracao do empregado e recolhidos pela empresa. Nao sao somados ao custo patronal.", n))
    S.append(Spacer(1, 2 * mm))
    inss_rows = [["Cenario", "INSS estimado"],
                 [f"Remuneracao integral de {brl(res['remuneracao_base'])} - tabela progressiva", brl(res["memoria_inss_empregado"]["total"])]]
    if res.get("inss_empregado_primeiro_mes") is not None:
        inss_rows.append([f"Remuneracao proporcional de {brl(res['remuneracao_primeiro_mes'])} no mes da admissao", brl(res["inss_empregado_primeiro_mes"])])
    S.append(tabela(inss_rows, [W - 50 * mm, 50 * mm], right_cols=(1,)))
    if ig:
        S.append(Spacer(1, 3 * mm))
        dedtxt = "desconto simplificado" if ig["deducao_usada"] == "simplificado" else "deducoes legais (INSS + dependentes)"
        ir_rows = [["IRRF - etapa (remuneracao integral)", "Calculo", "Valor"],
                   ["Rendimento tributavel mensal", "Remuneracao informada", brl(ig["base_tributavel"])],
                   ["Deducoes legais", f"INSS {brl(ig['inss'])} + {ig['dependentes']} dependente(s) {brl(ig['deducao_dependentes'])}", brl(ig["deducao_legal"])],
                   ["Desconto simplificado mensal", "Valor fixo de 2026", brl(ig["desconto_simplificado"])],
                   ["Deducao adotada", f"A mais vantajosa: {dedtxt}", brl(ig["deducao"])],
                   ["Base de calculo do IRRF", f"{brl(ig['base_tributavel'])} - {brl(ig['deducao'])}", brl(ig["base_calculo"])],
                   ["Imposto pela tabela progressiva", f"{brl(ig['base_calculo'])} x {pct(ig['aliquota'])} - {brl(ig['parcela_deduzir'])}", brl(ig["imposto_tabela"])],
                   ["Reducao de 2026 (Lei 15.270/2025)", "Limitada ao imposto apurado", brl(ig["reducao"])],
                   ["IRRF ESTIMADO", f"{brl(ig['imposto_tabela'])} - {brl(ig['reducao'])}", brl(ig["irrf"])]]
        S.append(KeepTogether(tabela(ir_rows, [62 * mm, W - 112 * mm, 50 * mm], right_cols=(2,), total_row=len(ir_rows) - 1)))
        ip = ir.get("primeiro_mes")
        if ip:
            S.append(Paragraph(f"No mes da admissao (remuneracao proporcional de {brl(ip['base_tributavel'])}): INSS {brl(ip['inss'])}, base de calculo do IRRF "
                               f"{brl(ip['base_calculo'])} e IRRF estimado de {brl(ip['irrf'])}.", sm))
        if res.get("salario_liquido_estimado") is not None:
            S.append(Paragraph(f"Salario liquido estimado do funcionario (remuneracao integral - INSS - IRRF): {brl(res['salario_liquido_estimado'])}.", sm))
        S.append(Paragraph("A apuracao definitiva do IRRF considera dependentes, pensao alimenticia, previdencia complementar, outros rendimentos pagos no mes pela mesma fonte, "
                           "a alternativa mais vantajosa entre deducoes legais e desconto simplificado e as regras especificas do 13o salario.", sm))
    else:
        S.append(Paragraph("Tabela de IRRF nao cadastrada para a vigencia da admissao.", sm))

    S.append(Paragraph("6. Resultado financeiro", h))
    r_rows = [
        ["Salario bruto mensal", brl(res["salario_bruto"])],
        ["Total de encargos patronais (sobre a folha mensal)", brl(res["total_encargos_patronais"])],
        ["Total de provisoes trabalhistas (ferias, 1/3, 13o e encargos)", brl(res["total_provisoes"])],
        ["Total de beneficios", brl(res["total_beneficios"])],
        ["CUSTO MENSAL ESTIMADO", brl(res["custo_mensal"])],
        ["   dos quais desembolso efetivo mensal (sem provisoes)", brl(res["desembolso_efetivo_mensal"])],
        ["CUSTO ANUAL ESTIMADO (12 meses)", brl(res["custo_anual"])],
        ["Encargos + provisoes sobre o salario", f"{res['percentual_encargos_sobre_salario']}%".replace(".", ",")],
        [f"Custo proporcional do 1o mes ({res['dias_primeiro_mes']}/{res['dias_do_mes']} dias)", brl(res["custo_primeiro_mes"])],
        ["Despesas pontuais de admissao", brl(res["despesas_pontuais"])],
        ["CUSTO TOTAL DA ADMISSAO (1o mes + pontuais)", brl(res["custo_total_admissao_primeiro_mes"])],
        ["Custo no ano civil da admissao (1o mes + meses restantes + pontuais)", brl(res["custo_ano_civil_admissao"])],
        ["Comparativo: custo real / salario bruto",
         f"{res['relacao_custo_salario']}x (a empresa gasta {brl(res['custo_extra_sobre_salario'])} alem do salario)"],
    ]
    S.append(tabela(r_rows, [W - 70 * mm, 70 * mm], head=False, right_cols=(1,), bold_rows=(4, 6, 10)))

    if res["avisos"] or res["nao_informados"]:
        S.append(Paragraph("7. Pendencias e custos nao informados", h))
        for a in res["avisos"]:
            S.append(Paragraph("- " + a, n))
        if res["nao_informados"]:
            S.append(Paragraph("- Custos nao informados (nao incluidos): " + ", ".join(res["nao_informados"]), n))

    S.append(Paragraph("8. Fundamentacao legal e memoria de calculo", h))
    for nt in res["notas"]:
        S.append(Paragraph("- " + nt, n))
    for k, v in enq["fontes_aliquotas"].items():
        S.append(Paragraph(f"- Origem de {k}: {v}", n))
    S.append(Paragraph("- Provisoes: ferias 1/12, 1/3 constitucional sobre a provisao de ferias e 13o 1/12; encargos aplicados apenas sobre as "
                       "provisoes (sem dupla incidencia). FGTS incide sobre 13o, ferias e 1/3.", n))
    S.append(Paragraph("- Primeiro mes: proporcional aos dias corridos da admissao ate o fim do mes. Descontos do empregado (INSS, IRRF, "
                       "parcela do VT) nao sao somados como custo.", n))
    S.append(Paragraph("Fontes oficiais:", n))
    for f in par.get("fontes", []):
        S.append(Paragraph(f"&bull; {f['item']}: {f['fonte']}", sm))
    if par.get("observacao") and not par.get("conferido_fonte_oficial"):
        S.append(Paragraph("Obs. parametros: " + par["observacao"], sm))
    doc.build(S, onFirstPage=_pagina, onLaterPages=_pagina)
    return buf.getvalue()
