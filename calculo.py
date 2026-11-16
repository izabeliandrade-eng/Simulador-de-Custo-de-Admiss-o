"""Motor de calculo do custo de admissao. Sem acesso a banco: recebe dados da empresa e parametros legais."""
from __future__ import annotations

import calendar
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

D = Decimal
CENT = D("0.01")
PARAMS_PATH = Path(__file__).with_name("parametros_legais.json")


def d(x) -> Decimal:
    return x if isinstance(x, Decimal) else D(str(x))


def r2(x: Decimal) -> Decimal:
    return d(x).quantize(CENT, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------- parametros legais
def carregar_parametros(data_ref: date, path: Path = PARAMS_PATH) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    vigs = sorted(cfg["vigencias"], key=lambda v: v["inicio"], reverse=True)
    for v in vigs:
        if v["inicio"] <= data_ref.isoformat():
            return {**v, "atualizado_em": cfg["atualizado_em"]}
    raise LookupError(f"Nao ha parametros legais cadastrados para {data_ref}. Atualize parametros_legais.json.")


# ---------------------------------------------------------------- enquadramento
REGIMES = {
    "MEI": "Simples Nacional - MEI",
    "SIMPLES_ANEXO_IV": "Simples Nacional - Anexo IV (CPP fora do DAS)",
    "SIMPLES_SUBSTITUIDA": "Simples Nacional - CPP substituida (Anexos I, II, III e/ou V)",
    "GERAL": "Regime geral (Lucro Presumido/Real) - tributacao previdenciaria nao substituida",
}


def enquadrar(emp: dict, lotacao: dict | None, ov: dict, par: dict) -> dict:
    """Define as aliquotas patronais a partir dos dados reais da empresa. `ov` = valores informados pelo usuario."""
    pend: list[str] = []
    notas: list[str] = []
    fonte: dict[str, str] = {}
    simples = emp.get("simples_optante")
    mei = emp.get("mei")
    iv = emp.get("anexo_iv")

    if simples is None:
        regime = "NAO_IDENTIFICADO"
        pend.append("Regime tributario nao identificado no cadastro: informe manualmente.")
    elif mei:
        regime, label = "MEI", "Simples Nacional - MEI"
    elif simples and iv:
        regime, label = "SIMPLES_ANEXO_IV", "Simples Nacional - Anexo IV (CPP fora do DAS)"
    elif simples:
        regime, label = "SIMPLES_SUBSTITUIDA", "Simples Nacional - CPP substituida (Anexos I, II, III e/ou V)"
    else:
        regime, label = "GERAL", "Regime geral (Lucro Presumido/Real) - tributacao previdenciaria nao substituida"
    if regime == "NAO_IDENTIFICADO":
        label = "Nao identificado"
    if ov.get("regime"):
        regime = ov["regime"]; label = REGIMES[regime] + " (informado pelo usuario)"
        pend = [p for p in pend if not p.startswith("Regime tributario")]

    # percentuais-base conforme regime
    if regime == "MEI":
        patronal, rat_on, terc_on = d(par["mei_contribuicao_patronal"]), False, False
        notas.append("MEI: contribuicao patronal de 3% sobre o salario + FGTS (LC 123/2006, art. 18-A).")
    elif regime == "SIMPLES_SUBSTITUIDA":
        patronal, rat_on, terc_on = D(0), False, False
        notas.append("CPP substituida: INSS patronal, RAT e terceiros estao dentro do DAS (LC 123/2006, art. 13, par. 3). Resta o FGTS.")
    elif regime == "SIMPLES_ANEXO_IV":
        patronal, rat_on, terc_on = d(par["inss_patronal_aliquota"]), True, False
        notas.append("Anexo IV: INSS patronal de 20% e RAT/FAP recolhidos a parte (art. 18, par. 5-C). Terceiros dispensados (art. 13, par. 3).")
    elif regime == "GERAL":
        patronal, rat_on, terc_on = d(par["inss_patronal_aliquota"]), True, True
    else:
        patronal, rat_on, terc_on = D(0), False, False
    fonte["patronal"] = "regra legal por enquadramento"

    folha = emp.get("folha") or {}
    if regime in ("GERAL", "SIMPLES_ANEXO_IV"):
        if folha.get("atividade_empresa_lei_12546"):
            pend.append("Cadastro indica atividade da Lei 12.546/2011 (desoneracao/CPRB). Confirme se ha reducao da contribuicao patronal "
                        "e informe a aliquota efetiva no campo de ajuste manual; a simulacao usa 20% ate haver confirmacao.")
        if folha.get("entidade_sem_fins_lucrativos") or (lotacao or {}).get("filantropia"):
            pend.append("Entidade sem fins lucrativos/filantropica: verifique isencao patronal (CEBAS) e informe aliquota manualmente se aplicavel.")
        if folha.get("cooperativa"):
            pend.append("Cooperativa: regras previdenciarias especificas; confirme as aliquotas manualmente.")

    # RAT / FAP / terceiros vindos do cadastro
    rat_cad = fap = terc_cad = None
    if lotacao:
        rat_cad = lotacao.get("perc_acid_trabalho")
        terc_cad = lotacao.get("perc_terceiro")
        rat_tab = lotacao.get("rat_tabela_cnae")
        if rat_cad in (None, 0) and rat_tab:
            rat_cad = rat_tab; fonte["rat"] = "tabela oficial por CNAE (cadastro sem aliquota)"
        else:
            fonte["rat"] = "cadastro da lotacao tributaria"
        if rat_cad and rat_tab and abs(float(rat_cad) - float(rat_tab)) > 1e-9:
            notas.append(f"RAT no cadastro ({rat_cad}%) difere da tabela oficial do CNAE {lotacao.get('cnae_lotacao')} ({rat_tab}%). Verifique.")
    fap = emp.get("fap")
    fonte["fap"] = f"FAP vigente desde {emp.get('fap_vigencia')}" if fap is not None else "nao cadastrado"

    # ajustes manuais
    if ov.get("inss_patronal") is not None:
        patronal = d(ov["inss_patronal"]) / 100; fonte["patronal"] = "informado pelo usuario"
    if ov.get("rat") is not None:
        rat_cad = ov["rat"]; fonte["rat"] = "informado pelo usuario"; rat_on = True
    if ov.get("fap") is not None:
        fap = ov["fap"]; fonte["fap"] = "informado pelo usuario"
    if ov.get("terceiros") is not None:
        terc_cad = ov["terceiros"]; fonte["terceiros"] = "informado pelo usuario"; terc_on = True
    else:
        fonte["terceiros"] = "cadastro da lotacao (FPAS/terceiros)" if terc_on else "nao devido pelo enquadramento"

    rat = rat_efetivo = terc = D(0)
    if rat_on:
        if rat_cad is None or fap is None:
            pend.append("RAT e/ou FAP indisponiveis: informe manualmente para calcular o encargo. Calculado como zero ate la.")
        else:
            rat = d(rat_cad) / 100
            rat_efetivo = rat * d(fap)
    if terc_on:
        if terc_cad is None:
            pend.append("Percentual de terceiros indisponivel: informe manualmente. Calculado como zero ate la.")
        else:
            terc = d(terc_cad) / 100
    if lotacao and lotacao.get("inexigibilidade_rat"):
        notas.append("Lotacao com marcacao de inexigibilidade de RAT; confirme se o RAT e devido.")

    return {
        "regime": regime, "regime_descricao": label,
        "aliq_patronal": patronal, "rat_aliq": rat, "fap": d(fap) if fap is not None else None,
        "rat_efetivo": rat_efetivo, "aliq_terceiros": terc,
        "fpas": (lotacao or {}).get("fpas"), "codigo_terceiros": (lotacao or {}).get("codigo_terceiro"),
        "pendencias": pend, "notas": notas, "fontes_aliquotas": fonte,
    }


# ---------------------------------------------------------------- calculo
def _linha(grupo, desc, base, aliq, valor, cat, obs=""):
    return {"grupo": grupo, "descricao": desc, "base": r2(base) if base is not None else None,
            "aliquota": aliq, "valor": r2(valor), "categoria": cat, "obs": obs}


def calcular(emp: dict, lotacao: dict | None, entrada: dict, par: dict) -> dict:
    """entrada: data_admissao(date), salario(Decimal), adicionais(Decimal), tipo_contrato, beneficios(dict), pontuais(dict), ajustes(dict)."""
    adm: date = entrada["data_admissao"]
    salario = d(entrada["salario"])
    adicionais = d(entrada.get("adicionais") or 0)
    tipo = entrada.get("tipo_contrato", "CLT indeterminado")
    ov = entrada.get("ajustes") or {}
    enq = enquadrar(emp, lotacao, ov, par)

    avisos = list(enq["pendencias"])
    if salario < d(par["salario_minimo"]) and tipo != "Aprendizagem":
        avisos.append(f"Salario abaixo do salario minimo vigente (R$ {par['salario_minimo']:.2f}) - verifique piso/jornada parcial.")
    remun = salario + adicionais  # base de incidencia

    dm = calendar.monthrange(adm.year, adm.month)[1]
    dias = dm - adm.day + 1
    fator = D(dias) / D(dm)

    fgts_aliq = d(par["fgts_aprendiz"] if tipo == "Aprendizagem" else par["fgts_aliquota"])
    enc_aliq = {"INSS patronal": enq["aliq_patronal"], "RAT ajustado pelo FAP": enq["rat_efetivo"],
                "Contribuicoes de terceiros": enq["aliq_terceiros"], "FGTS": fgts_aliq}
    aliq_total_enc = sum(enc_aliq.values(), D(0))

    L: list[dict] = []
    L.append(_linha("Remuneracao", "Salario bruto", salario, None, salario, "recorrente"))
    if adicionais:
        L.append(_linha("Remuneracao", "Adicionais salariais", adicionais, None, adicionais, "recorrente"))
    # Encargos sobre remuneracao mensal
    for nome, aliq in enc_aliq.items():
        L.append(_linha("Encargos patronais", nome, remun, aliq, remun * aliq, "recorrente"))

    # Provisoes (1/12 ferias, 1/3, 1/12 13o)
    terco = d(par["ferias_terco"])
    prov_ferias = remun / 12
    prov_terco = prov_ferias * terco
    prov_13 = remun / 12
    L.append(_linha("Provisoes", "Provisao de ferias (1/12)", remun, D(1) / 12, prov_ferias, "provisao"))
    L.append(_linha("Provisoes", "Adicional de 1/3 constitucional", prov_ferias, terco, prov_terco, "provisao"))
    L.append(_linha("Provisoes", "Provisao de 13o salario (1/12)", remun, D(1) / 12, prov_13, "provisao"))
    base_prov = prov_ferias + prov_terco + prov_13
    for nome, aliq in enc_aliq.items():
        L.append(_linha("Encargos das provisoes", f"{nome} s/ ferias, 1/3 e 13o", base_prov, aliq, base_prov * aliq, "provisao",
                        "Sem duplicidade: incide so sobre as provisoes, nao sobre o salario ja calculado."))

    # Beneficios (valores informados; nao presumidos)
    ben = entrada.get("beneficios") or {}
    nao_inf: list[str] = []
    vt = d(ben.get("vale_transporte") or 0)
    if vt:
        desc_vt = min(vt, remun * d(par["vale_transporte_desconto_empregado"]))
        L.append(_linha("Beneficios", "Vale-transporte (custo liquido da empresa)", vt, None, vt - desc_vt, "beneficio",
                        f"Bruto R$ {vt:.2f} menos participacao do empregado limitada a 6% do salario basico (R$ {desc_vt:.2f})."))
    for k, nome in (("vale_alimentacao", "Vale-alimentacao"), ("vale_refeicao", "Vale-refeicao"),
                    ("plano_saude", "Plano de saude"), ("plano_odonto", "Plano odontologico"),
                    ("seguro_vida", "Seguro de vida"), ("convencao_coletiva", "Beneficios de convencao coletiva"),
                    ("outros_beneficios", "Outros beneficios")):
        v = d(ben.get(k) or 0)
        if v:
            L.append(_linha("Beneficios", nome, v, None, v, "beneficio", "Considerado sem incidencia de encargos (natureza indenizatoria/PAT) - confirmar."))
        elif k != "outros_beneficios":
            nao_inf.append(nome)
    if vt == 0:
        nao_inf.append("Vale-transporte")

    # Pontuais de admissao
    pont = entrada.get("pontuais") or {}
    for k, nome in (("exame_admissional", "Exame admissional"), ("uniformes", "Uniformes"), ("epi", "Equipamentos de protecao (EPI)"),
                    ("treinamentos", "Treinamentos obrigatorios"), ("outros_custos", "Outros custos administrativos")):
        v = d(pont.get(k) or 0)
        if v:
            L.append(_linha("Despesas pontuais", nome, v, None, v, "pontual"))
        else:
            nao_inf.append(nome)

    def soma(cat=None, grupo=None):
        return sum((l["valor"] for l in L if (cat is None or l["categoria"] == cat) and (grupo is None or l["grupo"] == grupo)), D(0))

    rem = soma("recorrente", "Remuneracao")
    enc = soma("recorrente", "Encargos patronais")
    prov_puras = soma(grupo="Provisoes")
    enc_prov = soma(grupo="Encargos das provisoes")
    prov_total = prov_puras + enc_prov
    benef = soma("beneficio")
    pont_tot = soma("pontual")
    custo_mensal = rem + enc + prov_total + benef
    desembolso_mensal = rem + enc + benef

    primeiro_mes = r2(custo_mensal * fator)
    meses_restantes = 12 - adm.month
    custo_ano_civil = primeiro_mes + custo_mensal * meses_restantes + pont_tot

    res = {
        "enquadramento": {k: (str(v) if isinstance(v, Decimal) else v) for k, v in enq.items()},
        "linhas": L,
        "salario_bruto": r2(salario),
        "remuneracao_base": r2(remun),
        "total_encargos_patronais": r2(enc),
        "total_provisoes": r2(prov_total),
        "total_provisoes_sem_encargos": r2(prov_puras),
        "total_encargos_das_provisoes": r2(enc_prov),
        "total_beneficios": r2(benef),
        "custo_mensal": r2(custo_mensal),
        "desembolso_efetivo_mensal": r2(desembolso_mensal),
        "custo_anual": r2(custo_mensal * 12),
        "percentual_encargos_sobre_salario": r2((enc + prov_total) / remun * 100) if remun else D(0),
        "percentual_encargos_diretos": r2(enc / remun * 100) if remun else D(0),
        "aliquota_total_encargos_mensais": r2(aliq_total_enc * 100),
        "despesas_pontuais": r2(pont_tot),
        "dias_primeiro_mes": dias, "dias_do_mes": dm, "fator_primeiro_mes": fator.quantize(D("0.0001")),
        "custo_primeiro_mes": primeiro_mes,
        "custo_total_admissao_primeiro_mes": r2(primeiro_mes + pont_tot),
        "custo_ano_civil_admissao": r2(custo_ano_civil),
        "relacao_custo_salario": r2(custo_mensal / salario) if salario else D(0),
        "custo_extra_sobre_salario": r2(custo_mensal - salario),
        "nao_informados": sorted(set(nao_inf)),
        "avisos": avisos,
        "notas": enq["notas"],
    }
    # descontos do empregado: apenas informativos, NAO entram no custo
    res["memoria_inss_empregado"] = inss_empregado(remun, par)
    dep = int(entrada.get("dependentes") or 0)
    remun_prop = r2(remun * fator)
    inss_int = d(res["memoria_inss_empregado"]["total"])
    inss_prop = d(inss_empregado(remun_prop, par)["total"])
    res["inss_empregado_primeiro_mes"] = r2(inss_prop)
    res["remuneracao_primeiro_mes"] = remun_prop
    irrf_int = calcular_irrf(remun, inss_int, dep, par)
    irrf_prop = calcular_irrf(remun_prop, inss_prop, dep, par)
    res["irrf"] = {"integral": irrf_int, "primeiro_mes": irrf_prop, "dependentes": dep}
    if irrf_int is None:
        res["avisos"].append("Tabela de IRRF nao cadastrada para a vigencia da admissao: IRRF nao calculado.")
    else:
        res["salario_liquido_estimado"] = r2(remun - inss_int - d(irrf_int["irrf"]))
    return res


def inss_empregado(base: Decimal, par: dict) -> dict:
    """INSS descontado do empregado (progressivo). Informativo: nao e custo da empresa."""
    base = min(d(base), d(par["teto_inss"]))
    total, ant, det = D(0), D(0), []
    for f in par["tabela_inss_empregado"]:
        teto = d(f["ate"])
        if base > ant:
            parte = min(base, teto) - ant
            v = parte * d(f["aliquota"]); total += v
            det.append({"faixa_ate": float(teto), "aliquota": float(f["aliquota"]), "valor": float(r2(v))})
        ant = teto
    return {"total": float(r2(total)), "faixas": det, "obs": "Descontado do salario do empregado; nao compoe o custo da empresa."}


def calcular_irrf(base, inss, dependentes: int, par: dict) -> dict | None:
    """IRRF retido do empregado (informativo, nao e custo da empresa). Retorna None se a vigencia nao tiver tabela de IRRF."""
    cfg = par.get("irrf")
    if not cfg:
        return None
    base, inss = d(base), d(inss)
    ded_dep = d(cfg["deducao_dependente"]) * int(dependentes or 0)
    ded_legal = inss + ded_dep
    simpl = d(cfg["desconto_simplificado"])
    usa_simpl = simpl >= ded_legal
    deducao = simpl if usa_simpl else ded_legal
    base_calc = max(base - deducao, D(0))
    faixa = next(f for f in cfg["tabela"] if f["ate"] is None or base_calc <= d(f["ate"]))
    imposto = max(base_calc * d(faixa["aliquota"]) - d(faixa["deduzir"]), D(0))
    rd = cfg["reducao"]
    if base <= d(rd["limite_isencao"]):
        reducao = imposto
    elif base < d(rd["limite_fim"]):
        reducao = min(max(d(rd["constante"]) - d(rd["coeficiente"]) * base, D(0)), imposto)
    else:
        reducao = D(0)
    return {
        "base_tributavel": r2(base), "inss": r2(inss), "dependentes": int(dependentes or 0), "deducao_dependentes": r2(ded_dep),
        "deducao_legal": r2(ded_legal), "desconto_simplificado": r2(simpl), "deducao_usada": "simplificado" if usa_simpl else "legal",
        "deducao": r2(deducao), "base_calculo": r2(base_calc), "aliquota": d(faixa["aliquota"]), "parcela_deduzir": r2(d(faixa["deduzir"])),
        "imposto_tabela": r2(imposto), "reducao": r2(reducao), "irrf": r2(imposto - reducao),
    }
