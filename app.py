"""Simulador de custo de admissao - interface Streamlit (layout HUB Betel).
Executar:  streamlit run app.py
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pandas as pd
import streamlit as st

import calculo
import db
import historico
import tema
from relatorio_pdf import brl, gerar_pdf

st.set_page_config(page_title="Simulador de Custo de Admissão - HUB Betel", layout="wide", initial_sidebar_state="expanded")
tema.aplicar()
tema.sidebar_brand()
pagina = st.sidebar.radio("Menu", ["Simulador de custo de admissão", "Histórico de simulações"], label_visibility="collapsed")


def dec(v) -> Decimal:
    return Decimal(str(v or 0))


@st.cache_resource
def conexao():
    return db.get_conn()


def conn():
    try:
        c = conexao()
        c.cursor().execute("select 1")
        return c
    except Exception:
        conexao.clear()
        return conexao()


def pct_txt(a):
    return "" if a is None else f"{float(a) * 100:.2f}%".replace(".", ",")


# ============================================================ SIMULACAO
if pagina == "Simulador de custo de admissão":
    tema.cabecalho("Simulador de Custo de Admissão",
                   "Custo real de contratar, conforme o enquadramento tributário da empresa no Domínio — encargos, provisões e benefícios")

    tema.secao("Empresa e dados da admissão")
    c1, c2 = st.columns([3, 1])
    termo = c1.text_input("Pesquisar por razão social, nome fantasia ou CNPJ")
    inativas = c2.checkbox("Incluir inativas")
    d1, d2 = st.columns(2)
    data_adm = d1.date_input("Data de admissão", value=date.today(), format="DD/MM/YYYY")
    salario = d2.number_input("Salário bruto mensal (R$)", min_value=0.0, step=50.0, format="%.2f")

    try:
        achadas = db.buscar_empresas(conn(), termo, inativas) if termo else []
    except Exception as e:
        st.error(f"Falha ao consultar o banco: {e}")
        st.stop()
    if termo and not achadas:
        tema.aviso("Nenhuma empresa encontrada.")
    escolha = st.selectbox("Selecione a empresa", achadas, index=None, placeholder="Digite acima para pesquisar",
                           format_func=lambda r: f"{r['codi_emp']} - {r['nome_emp'].strip()} - {r['cgce_emp']}") if achadas else None
    if not escolha:
        st.stop()

    emp = db.carregar_empresa(conn(), escolha["codi_emp"], data_adm)  # somente leitura
    par = calculo.carregar_parametros(data_adm)

    # ---------------- dados do cadastro
    tema.secao(f"Cadastro · {emp['razao_social']}")
    regime_txt = ("MEI" if emp.get("mei") else "Simples Nacional" if emp.get("simples_optante") else
                  "Regime geral" if emp.get("simples_optante") is False else "Não identificado")
    tom = "red" if emp.get("simples_optante") is None else ""
    tema.kpis([
        (regime_txt, "Regime tributário", tom, f"Anexos: {', '.join(emp['anexos_simples']) or '-'}"),
        ("Sim" if emp.get("anexo_iv") else "Não", "Enquadrada no Anexo IV", "amber" if emp.get("anexo_iv") else ""),
        (emp["cnae_principal"] or "-", (emp["cnae_descricao"] or "CNAE principal")[:48], "", f"Secundários: {', '.join(emp['cnaes_secundarios']) or '-'}"),
        (str(emp["fap"]) if emp["fap"] is not None else "—", "FAP vigente", "red" if emp["fap"] is None else "green", emp.get("fap_vigencia") or "não cadastrado"),
    ])
    st.caption(f"CNPJ {emp['cnpj']} · Fantasia: {emp['nome_fantasia'] or '-'}")

    lots = emp["lotacoes"]
    lot = None
    if lots:
        idx = st.selectbox("Lotação tributária (FPAS / terceiros / RAT)", range(len(lots)),
                           format_func=lambda i: f"Lotação {lots[i]['i_servicos']} · FPAS {lots[i]['fpas']} · Terceiros {lots[i]['perc_terceiro']}% · RAT {lots[i]['perc_acid_trabalho']}% ({(lots[i]['descricao'] or '').strip()})")
        lot = lots[idx]
        st.caption(f"RAT da tabela oficial do CNAE {lot['cnae_lotacao']}: {lot['rat_tabela_cnae']}% · código de terceiros: {lot['codigo_terceiro']}")
    with st.expander("Estabelecimentos"):
        st.dataframe(pd.DataFrame(emp["estabelecimentos"]), hide_index=True)
    for av in emp["avisos"]:
        tema.aviso(av)

    # ---------------- ajustes manuais
    with st.expander("Ajustes manuais (ficam identificados como informados pelo usuário)"):
        ov: dict = {}
        if emp.get("simples_optante") is None:
            reg = st.selectbox("Regime tributário NÃO identificado no cadastro — informe", list(calculo.REGIMES), index=None,
                               format_func=lambda k: calculo.REGIMES[k])
            if reg:
                ov["regime"] = reg
        m1, m2, m3, m4 = st.columns(4)
        if m1.checkbox("Informar INSS patronal (%)"):
            ov["inss_patronal"] = m1.number_input("INSS patronal %", 0.0, 30.0, 20.0, 0.1)
        if m2.checkbox("Informar RAT (%)"):
            ov["rat"] = m2.number_input("RAT %", 0.0, 10.0, 1.0, 0.5)
        if m3.checkbox("Informar FAP"):
            ov["fap"] = m3.number_input("FAP", 0.5, 2.0, 1.0, 0.0001, format="%.4f")
        if m4.checkbox("Informar terceiros (%)"):
            ov["terceiros"] = m4.number_input("Terceiros %", 0.0, 10.0, 5.8, 0.1)

    tema.secao("Contratação, benefícios e custos de admissão")
    k1, k2, k3 = st.columns(3)
    tipo = k1.selectbox("Tipo de contrato", ["CLT indeterminado", "Contrato de experiência", "Aprendizagem", "Prazo determinado"])
    cargo = k2.text_input("Cargo (opcional)")
    adicionais = k3.number_input("Adicionais salariais mensais (R$)", min_value=0.0, step=10.0)
    dependentes = k1.number_input("Dependentes para IRRF", min_value=0, max_value=20, step=1, value=0)
    with st.expander("Benefícios mensais (valores informados; zero = não informado)"):
        g = st.columns(4)
        ben = {k: g[i % 4].number_input(lbl, min_value=0.0, step=10.0, key=k) for i, (k, lbl) in enumerate([
            ("vale_transporte", "Vale-transporte bruto"), ("vale_alimentacao", "Vale-alimentação"), ("vale_refeicao", "Vale-refeição"),
            ("plano_saude", "Plano de saúde"), ("plano_odonto", "Plano odontológico"), ("seguro_vida", "Seguro de vida"),
            ("convencao_coletiva", "Benefícios da convenção coletiva"), ("outros_beneficios", "Outros benefícios")])}
    with st.expander("Despesas pontuais de admissão"):
        g = st.columns(5)
        pont = {k: g[i].number_input(lbl, min_value=0.0, step=10.0, key=k) for i, (k, lbl) in enumerate([
            ("exame_admissional", "Exame admissional"), ("uniformes", "Uniformes"), ("epi", "EPI"),
            ("treinamentos", "Treinamentos"), ("outros_custos", "Outros custos")])}

    st.caption((f"Parâmetros legais: vigência {par['inicio']} (atualizado em {par['atualizado_em']}) · salário mínimo {brl(par['salario_minimo'])} · teto INSS {brl(par['teto_inss'])}"
                + ("" if par.get("conferido_fonte_oficial") else " · ATENÇÃO: conferir em fonte oficial")).replace("$", "\\$"))

    bloqueado = salario <= 0 or (emp.get("simples_optante") is None and "regime" not in ov)
    if st.button("Calcular", type="primary", disabled=bloqueado):
        entrada = {"data_admissao": data_adm, "salario": dec(salario), "adicionais": dec(adicionais), "tipo_contrato": tipo,
                   "cargo": cargo, "dependentes": int(dependentes), "beneficios": {k: dec(v) for k, v in ben.items()}, "pontuais": {k: dec(v) for k, v in pont.items()},
                   "ajustes": {k: (v if k == "regime" else dec(v)) for k, v in ov.items()}}
        st.session_state["sim"] = (emp, entrada, par, calculo.calcular(emp, lot, entrada, par))

    # ============================================================ RESULTADO
    if "sim" in st.session_state and st.session_state["sim"][0]["codi_emp"] == emp["codi_emp"]:
        emp_s, entrada, par_s, res = st.session_state["sim"]
        enq = res["enquadramento"]
        st.markdown("<hr style='border:0;border-top:1px solid #e6e9f2;margin:1.6rem 0'>", unsafe_allow_html=True)
        tema.secao("Resultado da simulação")
        tema.info(f"Enquadramento aplicado: <b>{enq['regime_descricao']}</b>")
        for av in res["avisos"]:
            tema.aviso(av)
        tema.kpis([
            (brl(res["custo_mensal"]), "Custo mensal estimado", "crim", f"{res['relacao_custo_salario']}x o salário bruto"),
            (brl(res["custo_anual"]), "Custo anual (12 meses)", ""),
            (f"{res['percentual_encargos_sobre_salario']}%".replace(".", ","), "Encargos + provisões sobre o salário", "amber"),
            (brl(res["custo_primeiro_mes"]), f"1º mês ({res['dias_primeiro_mes']}/{res['dias_do_mes']} dias)", "", "proporcional"),
            (brl(res["custo_total_admissao_primeiro_mes"]), "Custo total da admissão", "green", "1º mês + despesas pontuais"),
        ])

        esq, dir_ = st.columns([1, 1.25])
        with esq:
            comp = [("Salário e adicionais", float(res["remuneracao_base"])),
                    ("Encargos patronais", float(res["total_encargos_patronais"])),
                    ("Provisões (férias, 1/3, 13º)", float(res["total_provisoes_sem_encargos"])),
                    ("Encargos das provisões", float(res["total_encargos_das_provisoes"])),
                    ("Benefícios", float(res["total_beneficios"]))]
            tema.barras("Composição do custo mensal", [(n, v, brl(v)) for n, v in comp],
                   "Desembolso efetivo mensal (sem provisões): " + brl(res["desembolso_efetivo_mensal"]))
            enc = [(l["descricao"], float(l["valor"]), brl(l["valor"])) for l in res["linhas"] if l["grupo"] == "Encargos patronais"]
            tema.barras("Por encargo (sobre a folha mensal)", enc, "Origem: " + "; ".join(f"{k}: {v}" for k, v in enq["fontes_aliquotas"].items()))
        with dir_:
            cab = ["Descrição", "Base", "Alíquota", "Valor"]
            linhas, cls, grupo = [], [], None
            for l in res["linhas"]:
                if l["grupo"] != grupo:
                    grupo = l["grupo"]; linhas.append([grupo.upper(), "", "", ""]); cls.append("sub")
                linhas.append([l["descricao"], brl(l["base"]) if l["base"] is not None else "", pct_txt(l["aliquota"]), brl(l["valor"])]); cls.append("")
            linhas.append(["CUSTO MENSAL", "", "", brl(res["custo_mensal"])]); cls.append("hl")
            tema.tabela("Demonstrativo financeiro (mês cheio)", cab, linhas, cls)

        ir = res.get("irrf", {}).get("integral")
        if ir:
            ip = res["irrf"]["primeiro_mes"]
            tema.kpis([(brl(res["memoria_inss_empregado"]["total"]), "INSS do empregado (desconto em folha)", "", "não é custo da empresa"),
                       (brl(ir["irrf"]), "IRRF estimado (salário integral)", "green" if ir["irrf"] == 0 else "amber", f"{ir['dependentes']} dependente(s) · dedução {ir['deducao_usada']}"),
                       (brl(ip["irrf"]), "IRRF no mês da admissão", "", f"remuneração proporcional {brl(ip['base_tributavel'])}"),
                       (brl(res["salario_liquido_estimado"]), "Salário líquido estimado", "", "bruto − INSS − IRRF")])
            tema.tabela("IRRF · cálculo conforme tabela 2026 (informativo)", ["Etapa", "Cálculo", "Valor"], [
                ["Rendimento tributável", "Remuneração informada", brl(ir["base_tributavel"])],
                ["Deduções legais", f"INSS {brl(ir['inss'])} + {ir['dependentes']} dependente(s) {brl(ir['deducao_dependentes'])}", brl(ir["deducao_legal"])],
                ["Desconto simplificado", "Valor fixo 2026", brl(ir["desconto_simplificado"])],
                ["Dedução adotada", f"Mais vantajosa: {ir['deducao_usada']}", brl(ir["deducao"])],
                ["Base de cálculo", f"{brl(ir['base_tributavel'])} − {brl(ir['deducao'])}", brl(ir["base_calculo"])],
                ["Imposto pela tabela", f"{brl(ir['base_calculo'])} × {pct_txt(ir['aliquota'])} − {brl(ir['parcela_deduzir'])}", brl(ir["imposto_tabela"])],
                ["Redução Lei 15.270/2025", "Limitada ao imposto apurado", brl(ir["reducao"])],
                ["IRRF estimado", f"{brl(ir['imposto_tabela'])} − {brl(ir['reducao'])}", brl(ir["irrf"])]], [""] * 7 + ["hl"])
        if res["nao_informados"]:
            st.caption(("Custos não informados (fora do cálculo): " + ", ".join(res["nao_informados"])).replace("$", "\\$"))
        for nt in res["notas"]:
            st.caption(nt)

        u1, u2, u3 = st.columns([2, 1, 1])
        usuario = u1.text_input("Usuário (para o histórico)", value="")
        u2.write(""); u3.write("")
        if u2.button("Salvar no histórico"):
            sid = historico.salvar(usuario, emp_s, entrada, par_s, res)
            st.success(f"Simulação #{sid} salva.")
        u3.download_button("Exportar PDF", gerar_pdf(emp_s, entrada, par_s, res, usuario),
                           file_name=f"simulacao_admissao_{emp_s['cnpj']}_{entrada['data_admissao']}.pdf", mime="application/pdf")

# ============================================================ HISTORICO
else:
    tema.cabecalho("Histórico de Simulações", "Simulações de custo de admissão salvas, vinculadas à empresa selecionada")
    cod = st.session_state["sim"][0]["codi_emp"] if "sim" in st.session_state else None
    filtrar = st.checkbox("Somente da última empresa simulada", value=cod is not None, disabled=cod is None)
    rows = historico.listar(cod if filtrar else None)
    if not rows:
        tema.aviso("Nenhuma simulação salva.")
    else:
        tema.kpis([(len(rows), "Simulações salvas", ""), (len({r["codi_emp"] for r in rows}), "Empresas", "")])
        tema.tabela("Simulações", ["#", "Data", "Empresa", "Admissão", "Salário", "Custo mensal"],
                    [[r["id"], r["criado_em"].replace("T", " "), r["razao_social"], r["data_admissao"], brl(r["salario"]), brl(r["custo_mensal"])] for r in rows])
        sid = st.selectbox("Abrir simulação", [r["id"] for r in rows])
        s = historico.carregar(sid)
        pdf = gerar_pdf(s["empresa"], s["entrada"], s["parametros"], s["resultado"], s["usuario"] or "")
        st.download_button("Exportar PDF da simulação selecionada", pdf, file_name=f"simulacao_{sid}.pdf", mime="application/pdf")
