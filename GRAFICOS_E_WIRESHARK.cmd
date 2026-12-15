@echo off
chcp 65001 >nul
title TP Redes II - graficos e Wireshark
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py

:menu
cls
echo ==================================================================
echo   TP REDES II - graficos e capturas do Wireshark
echo   (usa a ultima pasta de resultados_meu_pc: rode o EXECUTAR.cmd antes)
echo ==================================================================
echo   [1] Gerar os graficos dos ultimos resultados
echo   [2] Gravar as capturas e abrir o Wireshark (precisa do Wireshark + Npcap)
echo   [3] Os dois
echo   [0] Sair
echo ==================================================================
choice /c 1230 /n /m "Escolha uma opcao: "
set OP=%errorlevel%
if %OP%==4 exit /b 0
echo.
choice /c SN /n /m "Esperar ENTER antes de cada passo? (S = sim, N = rodar direto) "
if errorlevel 2 (set PAUSA=) else (set PAUSA=--pausar)
if %OP%==1 call :graficos & goto fim
if %OP%==2 call :wireshark & goto fim
if %OP%==3 call :graficos & call :wireshark & goto fim
goto menu

:graficos
echo Instalando o matplotlib (so na primeira vez)...
%PY% -m pip install -q matplotlib >nul 2>&1
%PY% testar_tudo.py --so-graficos %PAUSA%
exit /b

:wireshark
%PY% testar_tudo.py --so-capturas --abrir-wireshark %PAUSA%
exit /b

:fim
echo.
echo Terminou. Aperte uma tecla para voltar ao menu.
pause >nul
goto menu
