@echo off
REM Pré-processador de Processos — TJCE
REM Este arquivo executa a interface gráfica para processamento de PDFs

python "%~dp0preprocessar_gui.py" %*
pause
