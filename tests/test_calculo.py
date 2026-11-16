import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from datetime import date
from decimal import Decimal as D
import calculo

PAR = calculo.carregar_parametros(date(2026, 11, 12))
LOT = {"fpas": 515, "codigo_terceiro": 0, "perc_terceiro": 5.8, "perc_acid_trabalho": 2.0, "rat_tabela_cnae": 2.0, "cnae_lotacao": "x"}

def emp(**k):
    base = dict(simples_optante=False, mei=False, anexo_iv=False, fap=1.0, fap_vigencia="2026-01-01", folha={})
    base.update(k); return base

def run(e, sal=3000, adm=date(2026, 12, 1), **x):
    return calculo.calcular(e, LOT, {"data_admissao": adm, "salario": D(sal), **x}, PAR)

def test_geral():
    r = run(emp())
    assert r["total_encargos_patronais"] == D("1074.00")
    enc = {l["descricao"]: l["valor"] for l in r["linhas"] if l["grupo"] == "Encargos patronais"}
    assert enc["INSS patronal"] == D("600.00") and enc["RAT ajustado pelo FAP"] == D("60.00")
    assert enc["Contribuicoes de terceiros"] == D("174.00") and enc["FGTS"] == D("240.00")
    assert r["total_provisoes_sem_encargos"] == D("583.33")

def test_simples_substituida_so_fgts():
    r = run(emp(simples_optante=True))
    assert r["total_encargos_patronais"] == D("240.00")

def test_anexo_iv_sem_terceiros():
    r = run(emp(simples_optante=True, anexo_iv=True))
    assert r["total_encargos_patronais"] == D("600.00") + D("60.00") + D("240.00")

def test_mei():
    assert run(emp(simples_optante=True, mei=True))["total_encargos_patronais"] == D("90.00") + D("240.00")

def test_aprendiz_fgts_2():
    r = run(emp(simples_optante=True), tipo_contrato="Aprendizagem")
    assert r["total_encargos_patronais"] == D("60.00")

def test_primeiro_mes_proporcional():
    r = run(emp(), adm=date(2026, 11, 16))
    assert r["dias_primeiro_mes"] == 15 and r["dias_do_mes"] == 30
    assert abs(r["custo_primeiro_mes"] - r["custo_mensal"] / 2) <= D("0.01")

def test_vt_liquido_e_nao_soma_desconto():
    r = run(emp(simples_optante=True), beneficios={"vale_transporte": D(400)})
    assert r["total_beneficios"] == D("400.00") - D("180.00")

def test_fap_ausente_gera_pendencia():
    r = run(emp(fap=None))
    assert any("FAP" in a for a in r["avisos"])

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
