"""Acesso SOMENTE LEITURA ao banco Dominio (SQL Anywhere, schema bethadba).

Credenciais: variaveis de ambiente ou arquivo .env desta pasta (nunca no codigo).
Toda consulta passa por `_select`, que recusa qualquer comando que nao seja SELECT.
"""
from __future__ import annotations

import os
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyodbc

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).with_name(".env"))
except ImportError:  # python-dotenv opcional
    pass


def _conn_str() -> str:
    g = os.getenv
    partes = [
        f"DRIVER={{{g('DB_DRIVER', 'SQL Anywhere 17')}}}",
        f"HOST={g('DB_HOST', '')}",
        f"ServerName={g('DB_SERVER_NAME', '')}",
        f"DATABASE={g('DB_NAME', 'contabil')}",
        f"UID={g('DB_USER', '')}",
        f"PWD={g('DB_PASSWORD', '')}",
        f"PORT={g('DB_PORT', '2638')}",
    ]
    return ";".join(partes) + ";"


def get_conn() -> pyodbc.Connection:
    conn = pyodbc.connect(_conn_str(), timeout=10)
    conn.setdecoding(pyodbc.SQL_CHAR, encoding="latin-1")
    return conn


_SELECT_RE = re.compile(r"^\s*select\b", re.I)


def _select(conn, sql: str, params: tuple = ()) -> list[dict]:
    if not _SELECT_RE.match(sql) or re.search(r";\s*\S", sql):
        raise PermissionError("Somente consultas SELECT sao permitidas.")
    cur = conn.cursor()
    cur.execute(sql, params)
    cols = [c[0].lower() for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _num(v):
    return float(v) if isinstance(v, Decimal) else v


def _limpa(d: dict | None) -> dict | None:
    return {k: _num(v) for k, v in d.items()} if d else d


def buscar_empresas(conn, termo: str, incluir_inativas: bool = False, limite: int = 50) -> list[dict]:
    termo = (termo or "").strip()
    if len(termo) < 2:
        return []
    digitos = re.sub(r"\D", "", termo)
    like = f"%{termo.upper()}%"
    cond = "(upper(nome_emp) like ? or upper(fantasia_emp) like ? or upper(razao_emp) like ?"
    params: list = [like, like, like]
    if digitos:
        cond += " or cgce_emp like ?"
        params.append(f"%{digitos}%")
    cond += ")"
    if not incluir_inativas:
        cond += " and stat_emp = 'A'"
    sql = (f"select top {int(limite)} codi_emp, nome_emp, fantasia_emp, razao_emp, cgce_emp, stat_emp "
           f"from bethadba.geempre where {cond} order by nome_emp")
    return _select(conn, sql, tuple(params))


def carregar_empresa(conn, codi_emp: int, data_ref: date) -> dict:
    """Le (sem alterar nada) todos os dados cadastrais/tributarios da empresa para a data de referencia."""
    avisos: list[str] = []
    emp = _select(conn, """select codi_emp, nome_emp, fantasia_emp, razao_emp, cgce_emp, stat_emp, tins_emp,
                           i_cnae20, cnae_emp, simples_emp, dsimples_emp
                           from bethadba.geempre where codi_emp = ?""", (codi_emp,))
    if not emp:
        raise LookupError(f"Empresa {codi_emp} nao encontrada.")
    e = emp[0]
    out: dict = {
        "codi_emp": codi_emp,
        "razao_social": (e["razao_emp"] or e["nome_emp"] or "").strip(),
        "nome_fantasia": (e["fantasia_emp"] or "").strip(),
        "cnpj": (e["cgce_emp"] or "").strip(),
        "situacao": e["stat_emp"],
        "tipo_inscricao": e["tins_emp"],
        "cnae_principal": (e["i_cnae20"] or "").strip(),
    }
    if out["tipo_inscricao"] not in (1, None):
        avisos.append("Tipo de inscricao diferente de CNPJ; verifique o cadastro.")

    cn = _select(conn, "select descricao from bethadba.gecnae20 where i_cnae20 = ?", (out["cnae_principal"],)) if out["cnae_principal"] else []
    out["cnae_descricao"] = cn[0]["descricao"].strip() if cn else ""
    if not out["cnae_principal"]:
        avisos.append("CNAE principal nao cadastrado.")

    # Vigencia mais recente <= data de referencia
    par = _select(conn, """select top 1 vigencia_par, simplesn_optante_par, simplesn_mei_par,
                           simplesn_anexo_i_par, simplesn_anexo_ii_par, simplesn_anexo_iii_par,
                           simplesn_anexo_iv_par, simplesn_anexo_v_par, simplesn_anexo_vi_par,
                           regime_apuracao_inss_rb, federais_regime_par
                           from bethadba.efparametro_vigencia where codi_emp = ? and vigencia_par <= ?
                           order by vigencia_par desc""", (codi_emp, data_ref))
    if par:
        p = par[0]
        out["parametros_fiscais"] = {k: p[k] for k in p}
        out["parametros_fiscais"]["vigencia_par"] = str(p["vigencia_par"])
        anexos = [r for r, k in (("I", "simplesn_anexo_i_par"), ("II", "simplesn_anexo_ii_par"),
                                 ("III", "simplesn_anexo_iii_par"), ("IV", "simplesn_anexo_iv_par"),
                                 ("V", "simplesn_anexo_v_par"), ("VI", "simplesn_anexo_vi_par")) if p[k] == "S"]
        out["simples_optante"] = p["simplesn_optante_par"] == "S"
        out["mei"] = p["simplesn_mei_par"] == "S"
        out["anexos_simples"] = anexos
        out["anexo_iv"] = "IV" in anexos
        out["regime_apuracao_inss_rb"] = p["regime_apuracao_inss_rb"]
    else:
        out.update(simples_optante=None, mei=None, anexos_simples=[], anexo_iv=None)
        avisos.append("Sem parametros fiscais (efparametro_vigencia) vigentes na data: regime tributario NAO identificado.")

    pf = _select(conn, """select classificacao_tributaria, atividade_empresa_lei_12546, cooperativa,
                          entidade_sem_fins_lucrativos from bethadba.foparmto where codi_emp = ?""", (codi_emp,))
    out["folha"] = _limpa(pf[0]) if pf else {}
    if not pf:
        avisos.append("Empresa sem parametros de folha (foparmto).")

    # Lotacoes tributarias (servicos) vigentes
    servs = _select(conn, """select v.i_servicos, v.vigencia, v.descricao, v.i_filiais, v.codigo_fpas, v.i_fpas,
                             v.perc_terceiro, v.codigo_terceiro, v.i_terceiros, v.perc_acid_trabalho,
                             v.tipo_informacao_aliquota_acidente_trabalho, v.i_cnae20, v.filantropia,
                             v.calcula_inss_empresa_lei_12546, v.competencia_fim_vigencia,
                             v.soma_codigos_suspensao_terceiros, v.inexigibilidade_rat
                             from bethadba.fovigencias_servico v
                             where v.codi_emp = ? and v.vigencia = (select max(x.vigencia) from bethadba.fovigencias_servico x
                                 where x.codi_emp = v.codi_emp and x.i_servicos = v.i_servicos and x.vigencia <= ?)
                             order by v.i_servicos""", (codi_emp, data_ref))
    lot = []
    for s in servs:
        s = _limpa(s)
        s["vigencia"] = str(s["vigencia"])
        s["competencia_fim_vigencia"] = str(s["competencia_fim_vigencia"]) if s["competencia_fim_vigencia"] else None
        fp = s["codigo_fpas"] or 0
        if not fp and s["i_fpas"]:
            t = _select(conn, "select codigo_fpas from bethadba.fofpas where i_fpas = ?", (int(s["i_fpas"]),))
            fp = t[0]["codigo_fpas"] if t else 0
        s["fpas"] = int(fp) if fp else None
        cnae_lot = s["i_cnae20"] or out["cnae_principal"]
        s["cnae_lotacao"] = cnae_lot
        # RAT da tabela oficial por CNAE (vigencia <= data) para conferencia
        r = _select(conn, """select top 1 aliquota from bethadba.foaliquota_acidente_trabalho_cnae
                             where i_cnae20 = ? and vigencia <= ? order by vigencia desc""", (cnae_lot, data_ref)) if cnae_lot else []
        s["rat_tabela_cnae"] = _num(r[0]["aliquota"]) if r else None
        lot.append(s)
    out["lotacoes"] = lot
    if not lot:
        avisos.append("Nenhuma lotacao tributaria (FPAS/terceiros/RAT) vigente encontrada.")

    # Estabelecimentos
    fil = _select(conn, "select i_filiais, nome, cgc, i_cnae20 from bethadba.fofiliais where codi_emp = ? order by i_filiais", (codi_emp,))
    out["estabelecimentos"] = fil
    out["cnaes_secundarios"] = sorted({f["i_cnae20"].strip() for f in fil
                                       if f["i_cnae20"] and f["i_cnae20"].strip() != out["cnae_principal"]})

    # FAP vigente
    fap = _select(conn, """select top 1 vigencia, fator from bethadba.fofiliais_fap
                           where codi_emp = ? and vigencia <= ? order by vigencia desc""", (codi_emp, data_ref))
    if fap:
        out["fap"] = _num(fap[0]["fator"]); out["fap_vigencia"] = str(fap[0]["vigencia"])
    else:
        fap = _select(conn, """select top 1 i_tabcalcfap as vigencia, fator from bethadba.fotabcalcfap
                               where codi_emp = ? and i_tabcalcfap <= ? order by i_tabcalcfap desc""", (codi_emp, data_ref))
        out["fap"] = _num(fap[0]["fator"]) if fap else None
        out["fap_vigencia"] = str(fap[0]["vigencia"]) if fap else None
    if out["fap"] is None:
        avisos.append("FAP vigente nao cadastrado.")
    out["avisos"] = avisos
    return out
