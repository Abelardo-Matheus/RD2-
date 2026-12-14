@echo off
chcp 65001 >nul
title TP Redes II - testes automaticos
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py
%PY% --version >nul 2>&1 || (
  echo Python nao encontrado. Instale em python.org marcando "Add python.exe to PATH".
  pause
  exit /b 1
)
echo ==================================================================
echo  Abra este arquivo nos DOIS computadores, conectados na mesma rede.
echo  O PRIMEIRO aberto vira o servidor B.
echo  O SEGUNDO aberto roda todos os testes e guarda os resultados.
echo  Se o Windows perguntar sobre o firewall, clique em PERMITIR.
echo ==================================================================
%PY% testar_tudo.py --dois-pcs %*
echo.
pause
