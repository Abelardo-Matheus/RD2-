@echo off
chcp 65001 >nul
title TP Redes II - testes e extras
cd /d "%~dp0codigo"
set PY=python
python --version >nul 2>&1 || set PY=py
%PY% --version >nul 2>&1 || (
  echo Python nao encontrado. Instale em python.org marcando "Add python.exe to PATH".
  pause
  exit /b 1
)
:: usado pelo EXECUTAR_UM_PC.cmd para rodar so os extras
if /i "%~1"=="extras" (
  call :extras
  exit /b
)

:menu
cls
echo ==================================================================
echo   TP REDES II - testes com explicacao de cada passo
echo ==================================================================
echo   [1] Testes do enunciado + os 3 extras  (abrir nos 2 PCs)
echo   [2] So os testes do enunciado          (abrir nos 2 PCs)
echo   [3] So os 3 extras                     (1 PC so, uns 2 minutos)
echo   [0] Sair
echo ==================================================================
echo  Opcoes 1 e 2: abra este arquivo nos DOIS computadores, na mesma
echo  rede, e escolha a mesma opcao. O PRIMEIRO aberto vira o servidor B;
echo  o SEGUNDO roda os testes. Se o Windows perguntar, PERMITA no firewall.
echo  Um computador so: use o EXECUTAR_UM_PC.cmd.
echo  Graficos e Wireshark: use o GRAFICOS_E_WIRESHARK.cmd depois.
echo ==================================================================
choice /c 1230 /n /m "Escolha uma opcao: "
set OP=%errorlevel%
if %OP%==4 exit /b 0
set IPOUTRO=
if %OP% LEQ 2 call :pedir_ip
echo.
echo  PASSO A PASSO: cada passo mostra o que faz, o comando e a saida.
choice /c SN /n /m "Esperar ENTER antes de cada passo? (S = sim, N = rodar direto) "
if errorlevel 2 (set PAUSA=) else (set PAUSA=--pausar)
if %OP%==1 goto tudo
if %OP%==2 call :testes & goto fim
if %OP%==3 call :extras & goto fim
goto menu

:pedir_ip
echo.
%PY% -c "import socket;s=socket.socket(2,2);s.connect(('8.8.8.8',80));print('  IP deste computador:',s.getsockname()[0])" 2>nul
echo  Os PCs se acham sozinhos por broadcast. Se a rede bloquear (ex.: Wi-Fi da
echo  faculdade), digite aqui o IP do OUTRO computador (so em um dos dois PCs).
set /p IPOUTRO="IP do outro computador (ENTER = procurar sozinho): "
exit /b

:tudo
call :testes
if "%RESULTADO%"=="3" (
  echo.
  echo Este computador foi o servidor B. Os extras rodam no outro computador.
  goto fim
)
call :extras
goto fim

:: ---------------------------------------------------------------- testes do enunciado
:testes
%PY% testar_tudo.py --dois-pcs --sem-capturas --sem-graficos %PAUSA% %IPOUTRO%
set RESULTADO=%errorlevel%
exit /b


:: ---------------------------------------------------------------- extras
:passo
echo.
echo ----------------------------------------------------------------------
echo  EXTRA ^| %~1
echo ----------------------------------------------------------------------
echo  O que faz: %~2
if defined PAUSA (
  echo  [ENTER] para executar este passo...
  pause >nul
)
exit /b

:extras
echo.
echo ======================================================================
echo   EXTRAS (BONUS): painel web, conexao rapida e criptografia
echo ======================================================================
call :passo "Preparar os extras" "cria os arquivos de teste que faltarem, acha uma porta UDP livre (5050 ou seguinte) e abre nela um servidor com o painel web ligado, em outra janela."
if not exist arquivos mkdir arquivos
if not exist arquivos\teste2MB.bin %PY% -c "import random; open('arquivos/teste2MB.bin', 'wb').write(random.Random(2000000).randbytes(2000000))"
if not exist arquivos\teste20MB.bin %PY% -c "import random; open('arquivos/teste20MB.bin', 'wb').write(random.Random(20000000).randbytes(20000000))"
if not exist mensagem_secreta.txt %PY% -c "open('mensagem_secreta.txt', 'w').write('Esta e uma mensagem secreta do TP de Redes II. ' * 4000)"
taskkill /fi "WINDOWTITLE eq Servidor dos extras*" /t /f >nul 2>&1
timeout /t 1 >nul
set PORTA=5050
:achar_porta
%PY% -c "import socket; socket.socket(2, 2).bind(('0.0.0.0', %PORTA%))" >nul 2>&1
if not errorlevel 1 goto porta_livre
echo  (porta UDP %PORTA% ocupada por outro programa, tentando a proxima)
set /a PORTA+=10
if %PORTA% LEQ 5150 goto achar_porta
echo  ERRO: nao achei porta UDP livre entre 5050 e 5150.
exit /b 1
:porta_livre
start "Servidor dos extras" cmd /k %PY% servidor.py --porta %PORTA% --painel
timeout /t 3 >nul
set SERV=--servidores 127.0.0.1:%PORTA%
echo  Conferindo se o servidor dos extras respondeu (porta UDP %PORTA%)...
%PY% cliente.py %SERV% list >nul 2>&1
if errorlevel 1 (
  echo.
  echo  ERRO: o servidor dos extras nao respondeu na porta %PORTA%.
  echo  Olhe a janela "Servidor dos extras": ela mostra o motivo.
  echo  Se ela nao existir, feche outras janelas do EXECUTAR e tente de novo.
  exit /b 1
)
echo  Servidor respondeu. O painel abre sozinho no navegador.

call :passo "Extra 1: painel web" "o painel abre sozinho no navegador (http://127.0.0.1:8080) e o cliente baixa 20 MB com RTT de 100 ms e 5 por cento de perda. O painel mostra ao vivo RTT, vazao, perdas, retransmissoes e a janela atual de quem envia (o servidor)."
echo   ^> python cliente.py %SERV% --rtt 100 --perda 0.05 get teste20MB.bin
%PY% cliente.py %SERV% --rtt 100 --perda 0.05 get teste20MB.bin
echo.
echo  Olhe o painel no navegador. Aperte uma tecla para continuar.
pause >nul

call :passo "Extra 2: conexao rapida - modo normal" "faz login (AUTH) e depois o pedido (GET), com RTT de 400 ms: 2 idas e voltas antes de comecar. Veja a linha Conexao estabelecida em ... ms."
echo   ^> python cliente.py %SERV% --rtt 400 get teste2MB.bin
%PY% cliente.py %SERV% --rtt 400 get teste2MB.bin

call :passo "Extra 2: conexao rapida - modo rapido (QUIC)" "manda a senha dentro do proprio pedido (GET): 1 ida e volta so, metade do tempo. E a ideia do QUIC, que junta conexao e criptografia num passo."
echo   ^> python cliente.py %SERV% --rtt 400 --rapido get teste2MB.bin
%PY% cliente.py %SERV% --rtt 400 --rapido get teste2MB.bin

call :passo "Extra 3: criptografia - upload cifrado" "envia um texto com --cripto: a senha nao passa pela rede (vai so uma prova dela), a chave e nova a cada conexao e cada pacote vai cifrado e com etiqueta. No fim aparece o comeco do pacote original e do cifrado."
echo   ^> python cliente.py %SERV% --cripto put mensagem_secreta.txt
%PY% cliente.py %SERV% --cripto put mensagem_secreta.txt

call :passo "Extra 3: criptografia - download cifrado com perda" "baixa 2 MB cifrados com RTT de 100 ms e 5 por cento de perda: os pacotes perdidos sao reenviados cifrados e o SHA-256 tem que bater."
echo   ^> python cliente.py %SERV% --cripto --rtt 100 --perda 0.05 get teste2MB.bin
%PY% cliente.py %SERV% --cripto --rtt 100 --perda 0.05 get teste2MB.bin

call :passo "Extra 3: criptografia - senha errada" "tenta o modo cifrado com a senha errada: a prova nao confere e o servidor recusa com senha incorreta."
echo   ^> python cliente.py %SERV% --cripto --senha errada get teste2MB.bin
%PY% cliente.py %SERV% --cripto --senha errada get teste2MB.bin

taskkill /fi "WINDOWTITLE eq Servidor dos extras*" /t /f >nul 2>&1
echo.
echo  Extras concluidos. O servidor dos extras foi fechado.
exit /b

:fim
echo.
echo Terminou. Aperte uma tecla para voltar ao menu.
pause >nul
goto menu
