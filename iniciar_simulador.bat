@echo off
cd /d "%~dp0"
set PY=C:\Users\izabelli\AppData\Local\Programs\Python\Python314\python.exe
if not exist "%PY%" set PY=python
echo Iniciando o Simulador de Custo de Admissao... (feche esta janela para encerrar)
"%PY%" -m streamlit run app.py --server.port 8503
pause
