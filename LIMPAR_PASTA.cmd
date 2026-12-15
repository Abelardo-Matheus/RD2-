@echo off
chcp 65001 >nul
title TP Redes II - limpar pasta
cd /d "%~dp0"
set PY=python
python --version >nul 2>&1 || set PY=py
%PY% limpar_pasta.py
echo.
pause
(goto) 2>nul & del "%~f0"
