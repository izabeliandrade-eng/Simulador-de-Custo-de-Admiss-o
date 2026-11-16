# Simulador de Custo de Admissao

Executar: `pip install -r requirements.txt` e `streamlit run app.py`

- Banco Dominio (SQL Anywhere) acessado SOMENTE LEITURA (`db.py` recusa qualquer comando que nao seja SELECT). Credenciais no `.env` (modelo em `.env.example`).
- Regime/Anexo IV: `efparametro_vigencia`; FPAS/terceiros/RAT: `fovigencias_servico`; FAP: `fofiliais_fap`; CNAE: `geempre`/`gecnae20`.
- Parametros legais: `parametros_legais.json` (por vigencia). Para atualizar, acrescente um bloco; nao precisa mexer no codigo. `conferido_fonte_oficial` esta `false` ate conferencia no texto oficial.
- Historico: SQLite local `historico_simulacoes.sqlite3` (o banco Dominio nunca e alterado).
- Testes do motor: `python tests/test_calculo.py`.

## Regras por enquadramento
| Enquadramento | INSS patronal | RAT x FAP | Terceiros | FGTS |
|---|---|---|---|---|
| Simples (CPP substituida) | nao | nao | nao | 8% |
| Simples Anexo IV | 20% | sim | nao | 8% |
| MEI | 3% | nao | nao | 8% |
| Regime geral | 20% | sim | % do cadastro | 8% |
Aprendiz: FGTS 2%.

## Pendencias conhecidas (nao presumidas)
- Desoneracao gradual (Lei 12.546/14.973), entidades sem fins lucrativos e cooperativas: o sistema avisa e permite informar a aliquota manualmente.
- Beneficios e custos pontuais nao informados ficam fora do calculo e sao listados como "nao informados".
- Lucro Presumido x Real nao e distinguido (nao altera encargos de folha).
