@echo off
chcp 65001 >nul
title TP Redes II - tudo em um computador so
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py
%PY% --version >nul 2>&1 || (
  echo Python nao encontrado. Instale em python.org marcando "Add python.exe to PATH".
  pause
  exit /b 1
)

:menu
cls
echo ==================================================================
echo   TP REDES II - TUDO EM UM COMPUTADOR SO (sem precisar de rede)
echo ==================================================================
echo   [1] Testes rapidos + os 3 extras  (arquivo de 20 MB, 1 repeticao, uns 7 min)
echo   [2] Testes completos              (arquivo de 80 MB, 3 repeticoes, uns 30 min)
echo   [3] So os 3 extras                (painel, conexao rapida, criptografia, uns 2 min)
echo   [0] Sair
echo ==================================================================
echo  Os dois servidores rodam NESTE computador: o A na porta 5100 e o B
echo  na 5101, com 60 ms de atraso extra para fingir que esta longe.
echo  O mini-CDN oficial (dois computadores) e o do EXECUTAR.cmd.
echo ==================================================================
choice /c 1230 /n /m "Escolha uma opcao: "
set OP=%errorlevel%
if %OP%==4 exit /b 0
echo.
echo  PASSO A PASSO: cada passo mostra o que faz, o comando e a saida.
choice /c SN /n /m "Esperar ENTER antes de cada passo? (S = sim, N = rodar direto) "
if errorlevel 2 (set PAUSA=) else (set PAUSA=--pausar)
if %OP%==1 call :rapido & call "%~dp0EXECUTAR.cmd" extras & goto fim
if %OP%==2 call :completo & goto fim
if %OP%==3 call "%~dp0EXECUTAR.cmd" extras & goto fim
goto menu

:rapido
%PY% testar_tudo.py --mb 20 --repeticoes 1 --sem-capturas --sem-graficos %PAUSA%
exit /b

:completo
%PY% testar_tudo.py --sem-capturas --sem-graficos %PAUSA%
exit /b

:fim
cd /d "%~dp0codigo"
echo.
echo Terminou. Os resultados ficam em resultados_meu_pc (graficos: GRAFICOS_E_WIRESHARK.cmd).
echo Aperte uma tecla para voltar ao menu.
pause >nul
goto menu
