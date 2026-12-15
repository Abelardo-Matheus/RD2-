# TP Redes de Computadores II (CSI510): transferência confiável sobre UDP

Integrantes: Matheus Abelardo Trevenzole Araújo (19.02.8108, matheus.trevenzoli@aluno.ufop.edu.br) · Carlos Henrique Brambati Gomes Sobrinho (21.1.8025, carlos.brambati@aluno.ufop.edu.br)

## Requisitos
- Python 3.11 ou mais novo (Windows, Linux ou macOS). Não precisa instalar nenhuma biblioteca.
- Só para os gráficos: `pip install matplotlib`

## Arquivos
| Arquivo | O que faz |
|---|---|
| `protocolo.py` | cabeçalho, simulação de rede e janela deslizante (parte comum) |
| `servidor.py` | servidor: login, lista, download e upload |
| `cliente.py` | cliente: list, get, put, escolha de servidor por RTT e medições |
| `experimentos.py` | roda os 4 cenários e gera o gráfico |
| `testar_tudo.py` | roda **todos** os testes do enunciado sozinho e salva os resultados |
| `painel.py` | **bônus:** painel web ao vivo (RTT, vazão, perdas, retransmissões e janela atual) |
| `cripto.py` | **bônus:** criptografia ponta a ponta (chave por sessão, dados cifrados e autenticados) |

## Testar tudo automaticamente
- **Com dois computadores:** dê dois cliques no `EXECUTAR.cmd` (pasta de cima) nos dois PCs, conectados à mesma
  rede, e escolha a opção **1** (testes + extras) ou **2** (só os testes) nos dois. O primeiro aberto vira o
  servidor B; o segundo roda todos os testes, explicando cada passo. Os resultados ficam em `resultados_meu_pc/`.
- **Um computador só:** dois cliques no `EXECUTAR_UM_PC.cmd` (pasta de cima): os servidores A e B rodam no
  mesmo PC (o B com +60 ms). Opção 1: testes rápidos (20 MB) + extras; 2: testes completos; 3: só os extras.
- **Gráficos e Wireshark:** depois, dois cliques no `GRAFICOS_E_WIRESHARK.cmd` (pasta de cima). Ele gera os
  gráficos da última pasta de resultados (`python testar_tudo.py --so-graficos`) e/ou grava as capturas e abre o
  Wireshark (`python testar_tudo.py --so-capturas --abrir-wireshark`).
- **Com um computador só:** `python testar_tudo.py` (ou `python testar_tudo.py --repeticoes 1`, mais rápido).

## Preparação
Crie o arquivo de teste de 80 MB dentro da pasta `arquivos`:
```
python -c "import os;os.makedirs('arquivos',exist_ok=True);open('arquivos/teste80MB.bin','wb').write(os.urandom(80_000_000))"
```

## Como usar
```
python servidor.py                              # porta 5000, senha redes2
python cliente.py list                          # lista os arquivos
python cliente.py get teste80MB.bin             # download (salva em downloads/)
python cliente.py put meu_arquivo.pdf           # upload
python cliente.py --rtt 100 --perda 0.05 get teste80MB.bin     # simula rede ruim
python cliente.py --corromper 0.01 get teste80MB.bin           # simula pacotes estragados
python experimentos.py teste80MB.bin            # 4 cenários x 3 repetições + gráfico
```

## Painel web (bônus)
Mostra **ao vivo**, no navegador, os números de quem está **enviando** o arquivo: RTT, vazão, perdas,
retransmissões e janela atual (pacotes no ar sem ACK / janela máxima), com um gráfico de vazão e RTT.
Usa só a biblioteca padrão do Python (`http.server`).

- **Jeito fácil:** `EXECUTAR.cmd` (pasta de cima), opção **3** (só os extras). Ele abre o servidor com o
  painel, abre o navegador e baixa um arquivo de 20 MB com RTT de 100 ms e 5% de perda.
- **Na mão:**
```
python servidor.py --painel                       # painel em http://localhost:8080
python cliente.py --rtt 100 --perda 0.05 get teste80MB.bin
```
No download quem envia é o servidor, então o painel fica no servidor. Para ver um upload ao vivo, use
`python cliente.py --painel put arquivo`.

Como funciona: durante o envio, `enviar_arquivo` (em `protocolo.py`) atualiza o dicionário `painel_dados`
a cada 0,25 s; o `painel.py` serve a página e o endereço `/dados` (JSON); a página pede `/dados` a cada
meio segundo e redesenha os números e o gráfico.

## Conexão rápida, inspirada no QUIC (bônus)
No modo normal, o cliente gasta **2 idas e voltas** antes de começar: `AUTH` (senha) → `OK`, depois
`GET` → `OK`. Com `--rapido`, a senha vai **dentro do próprio pedido** (`GET`, `PUT` ou `LIST`), e o
servidor faz o login e responde ao pedido de uma vez: **1 ida e volta**.

É a mesma ideia do QUIC, que junta o handshake de transporte e o da criptografia (TLS 1.3) num só,
gastando 1 RTT em vez dos 2 de TCP + TLS (e 0 RTT em reconexões). Quanto maior o RTT, maior o ganho:

| RTT simulado | normal (login + pedido) | rápido (pedido com senha) |
|---|---|---|
| 100 ms | 203 ms | 102 ms |
| 400 ms | 802 ms | 401 ms |

```
python cliente.py --rtt 400 get teste1MB.bin             # normal
python cliente.py --rtt 400 --rapido get teste1MB.bin    # rápido
```
Ou `EXECUTAR.cmd` (pasta de cima), opção **3**, que roda os dois e mostra a linha
"Conexão estabelecida em ... ms" de cada um. Senha errada no modo rápido continua dando "senha incorreta".

## Criptografia ponta a ponta, inspirada no QUIC (bônus)
Com `--cripto` no cliente (o servidor aceita sozinho, sem opção nenhuma):
- **a senha não passa pela rede**: o cliente sorteia um número de 16 bytes (nonce) e manda só uma *prova*
  de que sabe a senha, `HMAC-SHA256(senha, nonce)`, que o servidor confere;
- **cada conexão tem uma chave nova**, calculada dos dois lados a partir da senha e do nonce;
- **os dados vão cifrados**: cada pacote DATA é misturado (XOR) com um fluxo `SHAKE-256(chave + seq)`;
- **cada pacote é autenticado**: leva no fim uma etiqueta de 16 bytes, `HMAC-SHA256(chave, seq + cifrado)`.
  Pacote alterado ou chave errada: a etiqueta não confere e o pacote é descartado.

Só usa a biblioteca padrão (`hashlib`, `hmac`, `os`). O QUIC usa AES-GCM ou ChaCha20-Poly1305 dentro do
TLS 1.3; a ideia é a mesma: cifrar e autenticar cada pacote com uma chave que só os dois lados têm.
Os 16 bytes da etiqueta cabem na MTU: 1400 + 16 + 17 + 28 = 1461 bytes.

```
python cliente.py --cripto get teste80MB.bin
python cliente.py --cripto put mensagem_secreta.txt     # mostra o começo do pacote original e cifrado
```
Ou `EXECUTAR.cmd` (pasta de cima), opção **3**.
O modo cifrado também junta login e pedido (1 ida e volta), como o modo rápido.

## Mini-CDN (dois servidores)
```
# máquina 1 e máquina 2:
python servidor.py
# (opcional, para simular um servidor longe:  python servidor.py --atraso 60)
# cliente:
python cliente.py --servidores IP1:5000,IP2:5000 get teste80MB.bin
```
O cliente mede o RTT dos dois servidores e baixa do mais rápido.
No Windows, permita o Python no firewall (rede privada) quando ele pedir.

## Opções
Cliente: `--servidores` · `--senha` · `--janela N` (1 = stop-and-wait) · `--rtt MS` · `--perda P` ·
`--corromper P` · `--csv ARQUIVO` · `--painel` · `--rapido` · `--cripto`
Servidor: `--porta` · `--senha` · `--pasta` · `--atraso MS` · `--painel`
