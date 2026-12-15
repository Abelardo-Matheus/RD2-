@echo off
chcp 65001 >nul
title TP Redes II - refazer mini-CDN e graficos
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py
echo Instalando o matplotlib (para os graficos)...
%PY% -m pip install matplotlib
echo.
echo ==================================================================
echo  Abra este arquivo nos DOIS computadores, na mesma rede.
echo  O ULTIMO aberto refaz o mini-CDN e os graficos (uns 3 minutos)
echo  e completa a ultima pasta de resultados_meu_pc.
echo ==================================================================
echo.
echo  PASSO A PASSO: cada passo mostra na tela o que faz, o comando
echo  que esta rodando e a saida do cliente.
choice /c SN /n /m "Esperar ENTER antes de cada passo? (S = sim, N = rodar direto) "
if errorlevel 2 (set PAUSA=) else (set PAUSA=--pausar)
%PY% testar_tudo.py --dois-pcs --so-cdn-e-graficos %PAUSA% %*
echo.
pause
