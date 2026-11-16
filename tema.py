"""Tema visual no padrao do HUB Betel (menu lateral azul-marinho, cartoes, KPIs coloridos, barras e tabelas)."""
from __future__ import annotations

import html

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Raleway:wght@400;500;600;700;800&display=swap');
:root{--navy:#0f1d8a;--navy2:#2b35a8;--ink:#16206b;--muted:#6b7394;--line:#e6e9f2;--bg:#f4f6fc;}
html,body,[class*="css"],.stApp{font-family:'Raleway',sans-serif !important;}
.stApp{background:var(--bg);}
header[data-testid="stHeader"],footer,#MainMenu{display:none !important;}
.block-container{padding:0 2.2rem 3rem 2.2rem !important;max-width:100% !important;}

/* menu lateral */
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0f1d8a 0%,#1f2a9c 55%,#2f38ad 100%);width:290px !important;}
section[data-testid="stSidebar"] *{color:#e9ecff;}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{display:none;}
.brand{display:flex;align-items:center;gap:10px;padding:6px 4px 0 4px;}
.brand .b{font-size:2.1rem;font-weight:800;color:#fff;line-height:1;border-right:1px solid rgba(255,255,255,.35);padding-right:10px;}
.brand .t{font-size:1.9rem;font-weight:700;color:#fff;line-height:1}
.brand .s{display:block;font-size:.95rem;font-weight:400;color:#b9c0f0;margin-top:2px}
.hub{letter-spacing:.2em;font-size:.72rem;font-weight:700;color:#aab3ee;margin:14px 4px 14px;padding-bottom:16px;border-bottom:1px solid rgba(255,255,255,.18);}
section[data-testid="stSidebar"] [role="radiogroup"]{gap:2px;}
section[data-testid="stSidebar"] [role="radiogroup"] label{padding:12px 14px;border-radius:12px;width:100%;}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(255,255,255,.10);}
section[data-testid="stSidebar"] [role="radiogroup"] label>div:first-child{display:none;}
section[data-testid="stSidebar"] [role="radiogroup"] p{font-weight:700;font-size:1.02rem;}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:rgba(255,255,255,.16);}

/* cabecalho da pagina */
.pg-head{background:#fff;margin:0 -2.2rem 1.6rem -2.2rem;padding:1.6rem 2.2rem 1.3rem;border-bottom:1px solid var(--line);}
.pg-head h1{color:var(--navy);font-weight:800;font-size:2.1rem;margin:0;padding:0;letter-spacing:-.01em;}
.pg-head p{color:var(--muted);margin:.45rem 0 0;font-size:1.05rem;}
.sec-title{color:var(--navy);font-weight:800;font-size:1.25rem;margin:.2rem 0 1rem;}

/* cartoes */
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px;box-shadow:0 1px 2px rgba(20,30,100,.04);margin-bottom:18px;}
.card h4{margin:0 0 14px;font-size:.84rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);font-weight:700;}
.kpis{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:18px;}
.kpi{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 22px;min-width:200px;flex:1 1 200px;max-width:340px;}
.kpi .n{white-space:nowrap;font-size:1.85rem;font-weight:800;line-height:1.1;color:#3a4fd0;}
.kpi .l{color:var(--muted);font-size:.95rem;margin-top:6px}
.kpi .x{color:#9aa1bd;font-size:.8rem;margin-top:6px}
.kpi.red{background:#fff5f5;border-color:#f5cccc}.kpi.red .n{color:#b21f4d}
.kpi.amber{background:#fffaf0;border-color:#f1dfb2}.kpi.amber .n{color:#b45309}
.kpi.green .n{color:#15803d}.kpi.dred{background:#fff5f5;border-color:#f5cccc}.kpi.dred .n{color:#a31515}
.kpi.crim .n{color:#b21f4d}

/* barras */
.bar-row{display:flex;align-items:center;gap:14px;margin:9px 0;color:var(--ink);font-size:.98rem}
.bar-row .nm{width:230px;flex:none}
.bar-row .tr{flex:1;background:#eceffa;border-radius:999px;height:18px;overflow:hidden}
.bar-row .fl{height:100%;border-radius:999px;background:linear-gradient(90deg,#3b4fd1,#6a79e6)}
.bar-row .vl{width:110px;text-align:right;color:var(--ink);flex:none}

/* tabela */
table.t{width:100%;border-collapse:collapse;font-size:.95rem;color:var(--ink)}
table.t th{background:#f3f5fc;color:#5b66c4;text-transform:uppercase;font-size:.74rem;letter-spacing:.06em;text-align:right;padding:11px 14px;font-weight:700}
table.t th:first-child,table.t td:first-child{text-align:left}
table.t td{white-space:nowrap;padding:12px 14px;border-top:1px solid #edf0f8;text-align:right}
table.t tr.hl td{background:#f8f9fe;font-weight:700;color:#3a4fd0}
table.t tr.sub td{background:#fafbff;font-weight:700;color:var(--navy)}
.note{color:#9aa1bd;font-size:.85rem;margin-top:8px}
.warn{background:#fffaf0;border:1px solid #f1dfb2;color:#8a5a0b;border-radius:12px;padding:10px 14px;margin:6px 0;font-size:.93rem}
.info{background:#eef1ff;border:1px solid #d5dbfb;color:var(--navy);border-radius:12px;padding:10px 14px;margin:6px 0 14px;font-size:.95rem}

/* widgets */
div[data-testid="stTextInput"] input,div[data-testid="stNumberInput"] input,div[data-baseweb="select"]>div,div[data-testid="stDateInput"] input{border-radius:10px !important;background:#fff !important;}
.stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:700;border:1px solid var(--line);background:#fff;color:var(--navy);padding:.55rem 1.2rem;}
.stButton>button[kind="primary"]{background:linear-gradient(135deg,#3a47c4,#2b35a8);color:#fff;border:0;}
div[data-testid="stExpander"]{background:#fff;border:1px solid var(--line);border-radius:14px;}
label,.stMarkdown p{color:var(--ink);}
</style>
"""


def aplicar():
    st.markdown(CSS, unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        '<div class="brand"><span class="b">B</span><span class="t">Betel<span class="s">_Contabilidade</span></span></div>'
        '<div class="hub">HUB INTERNO</div>', unsafe_allow_html=True)


def cabecalho(titulo: str, subtitulo: str):
    st.markdown(f'<div class="pg-head"><h1>{html.escape(titulo)}</h1><p>{html.escape(subtitulo)}</p></div>', unsafe_allow_html=True)


def secao(txt: str):
    st.markdown(f'<div class="sec-title">{html.escape(txt)}</div>', unsafe_allow_html=True)


def kpis(itens: list[tuple]):
    """itens: (valor, rotulo, tom, extra) com tom in '', red, amber, green, dred, crim."""
    h = '<div class="kpis">'
    for it in itens:
        v, l, tom, x = (list(it) + ["", ""])[:4]
        h += f'<div class="kpi {tom}"><div class="n">{html.escape(str(v))}</div><div class="l">{html.escape(l)}</div>'
        h += f'<div class="x">{html.escape(x)}</div>' if x else ""
        h += "</div>"
    st.markdown(h + "</div>", unsafe_allow_html=True)


def barras(titulo: str, itens: list[tuple[str, float, str]], nota: str = ""):
    """itens: (nome, valor numerico, texto exibido)."""
    mx = max([i[1] for i in itens] + [1e-9])
    h = f'<div class="card"><h4>{html.escape(titulo)}</h4>'
    for nm, v, txt in itens:
        h += (f'<div class="bar-row"><span class="nm">{html.escape(nm)}</span><span class="tr"><span class="fl" style="display:block;width:{max(v / mx * 100, 1):.1f}%"></span></span>'
              f'<span class="vl">{html.escape(txt)}</span></div>')
    h += f'<div class="note">{html.escape(nota)}</div>' if nota else ""
    st.markdown(h + "</div>", unsafe_allow_html=True)


def tabela(titulo: str, cabec: list[str], linhas: list[list], classes: list[str] | None = None):
    h = f'<div class="card"><h4>{html.escape(titulo)}</h4><table class="t"><tr>' + "".join(f"<th>{html.escape(c)}</th>" for c in cabec) + "</tr>"
    for i, ln in enumerate(linhas):
        cl = (classes[i] if classes else "") or ""
        h += f'<tr class="{cl}">' + "".join(f"<td>{html.escape(str(c))}</td>" for c in ln) + "</tr>"
    st.markdown(h + "</table></div>", unsafe_allow_html=True)


def aviso(txt: str):
    st.markdown(f'<div class="warn">&#9888;&#65039; {html.escape(txt)}</div>', unsafe_allow_html=True)


def info(txt: str):
    st.markdown(f'<div class="info">{txt}</div>', unsafe_allow_html=True)
