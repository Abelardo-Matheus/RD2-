@echo off
chcp 65001 >nul
title TP Redes II - capturar e abrir no Wireshark
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py
echo ==================================================================
echo  1) grava o trafego de todos os testes (login, erros, download
echo     com perda, upload e escolha de servidor) - uns 2 minutos
echo  2) instala o dissector e abre a captura no Wireshark
echo ==================================================================
echo.
echo  PASSO A PASSO: cada passo mostra na tela o que faz, o comando
echo  que esta rodando e a saida do cliente.
choice /c SN /n /m "Esperar ENTER antes de cada passo? (S = sim, N = rodar direto) "
if errorlevel 2 (set PAUSA=) else (set PAUSA=--pausar)
%PY% testar_tudo.py --so-capturas --abrir-wireshark %PAUSA% %*
echo.
pause
