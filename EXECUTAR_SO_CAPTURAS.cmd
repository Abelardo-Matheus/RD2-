@echo off
chcp 65001 >nul
title TP Redes II - capturas do Wireshark
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py
echo ==================================================================
echo  Grava as capturas do Wireshark (so neste computador, ~1 minuto).
echo  Precisa do Wireshark instalado com o Npcap (Support loopback traffic).
echo ==================================================================
%PY% testar_tudo.py --so-capturas %*
echo.
pause
