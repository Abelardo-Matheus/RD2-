@echo off
chcp 65001 >nul
title TP Redes II - transferencia confiavel sobre UDP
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
echo   TP REDES II - transferencia confiavel de arquivos sobre UDP
echo ==================================================================
echo   [1] TUDO: testes do enunciado (abrir nos 2 PCs) + os 3 extras
echo   [2] So os testes do enunciado (abrir nos 2 PCs)
echo   [3] So refazer o mini-CDN e os graficos (abrir nos 2 PCs)
echo   [4] So gravar as capturas e abrir o Wireshark
echo   [5] Extra: painel web (RTT, vazao, perdas, retransmissoes, janela)
echo   [6] Extra: conexao rapida, inspirada no QUIC
echo   [7] Extra: criptografia ponta a ponta, inspirada no QUIC
echo   [8] Os 3 extras em sequencia (5, 6 e 7)
echo   [0] Sair
echo ==================================================================
echo  Opcoes 1, 2 e 3: abra este arquivo nos DOIS computadores, na mesma
echo  rede, e escolha a mesma opcao. O PRIMEIRO aberto vira o servidor B;
echo  o SEGUNDO roda os testes. Se o Windows perguntar, PERMITA no firewall.
echo ==================================================================
choice /c 123456780 /n /m "Escolha uma opcao: "
set OP=%errorlevel%
if %OP%==9 exit /b 0
set PAUSA=
if %OP% LEQ 4 (
  echo.
  echo  PASSO A PASSO: cada passo mostra o que faz, o comando e a saida.
  choice /c SN /n /m "Esperar ENTER antes de cada passo? (S = sim, N = rodar direto) "
  if errorlevel 2 (set PAUSA=) else (set PAUSA=--pausar)
)
if %OP%==1 goto tudo
if %OP%==2 call :testes & goto fim
if %OP%==3 call :so_cdn & goto fim
if %OP%==4 call :capturas & goto fim
if %OP%==5 call :abrir_servidor & call :painel & call :fechar_servidor & goto fim
if %OP%==6 call :abrir_servidor & call :rapida & call :fechar_servidor & goto fim
if %OP%==7 call :abrir_servidor & call :cripto & call :fechar_servidor & goto fim
if %OP%==8 call :extras & goto fim
goto menu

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
%PY% -m pip install -q matplotlib >nul 2>&1
%PY% testar_tudo.py --dois-pcs %PAUSA%
set RESULTADO=%errorlevel%
exit /b

:so_cdn
%PY% -m pip install -q matplotlib >nul 2>&1
%PY% testar_tudo.py --dois-pcs --so-cdn-e-graficos %PAUSA%
exit /b

:capturas
%PY% testar_tudo.py --so-capturas --abrir-wireshark %PAUSA%
exit /b

:: ---------------------------------------------------------------- extras
:extras
call :abrir_servidor
call :painel
call :rapida
call :cripto
call :fechar_servidor
exit /b

:abrir_servidor
if not exist arquivos mkdir arquivos
echo Preparando os arquivos de teste...
if not exist arquivos\teste2MB.bin %PY% -c "import random; open('arquivos/teste2MB.bin', 'wb').write(random.Random(2000000).randbytes(2000000))"
if not exist arquivos\teste20MB.bin %PY% -c "import random; open('arquivos/teste20MB.bin', 'wb').write(random.Random(20000000).randbytes(20000000))"
if not exist mensagem_secreta.txt %PY% -c "open('mensagem_secreta.txt', 'w').write('Esta e uma mensagem secreta do TP de Redes II. ' * 4000)"
echo Abrindo o servidor dos extras (porta 5050, com painel) em outra janela...
start "Servidor dos extras" %PY% servidor.py --porta 5050 --painel
timeout /t 2 >nul
set SERV=--servidores 127.0.0.1:5050
exit /b

:fechar_servidor
taskkill /fi "WINDOWTITLE eq Servidor dos extras*" /t /f >nul 2>&1
exit /b

:painel
echo.
echo ======================= EXTRA 1: PAINEL WEB =======================
echo  Abre http://localhost:8080 no navegador e baixa 20 MB com RTT de
echo  100 ms e 5%% de perda. Olhe o navegador durante o download.
echo ===================================================================
start "" http://localhost:8080
timeout /t 3 >nul
%PY% cliente.py %SERV% --rtt 100 --perda 0.05 get teste20MB.bin
echo.
echo Olhe o painel no navegador. Aperte uma tecla para continuar.
pause >nul
exit /b

:rapida
echo.
echo ============ EXTRA 2: CONEXAO RAPIDA (inspirada no QUIC) ============
echo  Mesmo download com RTT de 400 ms nos dois modos:
echo    normal: AUTH (senha) e depois GET (pedido) = 2 idas e voltas
echo    rapido: GET com a senha dentro             = 1 ida e volta
echo  Compare as linhas "Conexao estabelecida em ... ms".
echo ===================================================================
echo ----- MODO NORMAL -----
%PY% cliente.py %SERV% --rtt 400 get teste2MB.bin
echo ----- MODO RAPIDO -----
%PY% cliente.py %SERV% --rtt 400 --rapido get teste2MB.bin
echo.
echo Aperte uma tecla para continuar.
pause >nul
exit /b

:cripto
echo.
echo ========= EXTRA 3: CRIPTOGRAFIA PONTA A PONTA (inspirada no QUIC) =========
echo  A senha nao passa pela rede, cada conexao tem uma chave nova e cada
echo  pacote vai cifrado, com uma etiqueta que detecta qualquer alteracao.
echo ===========================================================================
echo ----- UPLOAD CIFRADO de um texto (compare o pacote original e o cifrado) -----
%PY% cliente.py %SERV% --cripto put mensagem_secreta.txt
echo ----- DOWNLOAD CIFRADO com RTT de 100 ms e 5%% de perda -----
%PY% cliente.py %SERV% --cripto --rtt 100 --perda 0.05 get teste2MB.bin
echo ----- SENHA ERRADA no modo cifrado -----
%PY% cliente.py %SERV% --cripto --senha errada get teste2MB.bin
exit /b

:fim
echo.
echo Terminou. Aperte uma tecla para voltar ao menu.
pause >nul
goto menu
