"""Historico de simulacoes em SQLite LOCAL (o banco Dominio nunca e alterado)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("historico_simulacoes.sqlite3")


def _j(o) -> str:
    return json.dumps(o, ensure_ascii=False, default=str)


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.execute("""create table if not exists simulacoes (
        id integer primary key autoincrement, criado_em text, usuario text, codi_emp integer, cnpj text,
        razao_social text, data_admissao text, salario text, custo_mensal text,
        entrada text, empresa text, parametros text, resultado text)""")
    return c


def salvar(usuario: str, empresa: dict, entrada: dict, parametros: dict, resultado: dict) -> int:
    with _conn() as c:
        cur = c.execute(
            "insert into simulacoes (criado_em,usuario,codi_emp,cnpj,razao_social,data_admissao,salario,custo_mensal,"
            "entrada,empresa,parametros,resultado) values (?,?,?,?,?,?,?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), usuario, empresa["codi_emp"], empresa["cnpj"],
             empresa["razao_social"], str(entrada["data_admissao"]), str(entrada["salario"]),
             str(resultado["custo_mensal"]), _j(entrada), _j(empresa), _j(parametros), _j(resultado)))
        return cur.lastrowid


def listar(codi_emp: int | None = None) -> list[dict]:
    q = "select id,criado_em,usuario,codi_emp,razao_social,data_admissao,salario,custo_mensal from simulacoes"
    p: tuple = ()
    if codi_emp is not None:
        q += " where codi_emp=?"; p = (codi_emp,)
    with _conn() as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute(q + " order by id desc", p)]


def carregar(sim_id: int) -> dict:
    with _conn() as c:
        c.row_factory = sqlite3.Row
        r = c.execute("select * from simulacoes where id=?", (sim_id,)).fetchone()
    out = dict(r)
    for k in ("entrada", "empresa", "parametros", "resultado"):
        out[k] = json.loads(out[k])
    return out
