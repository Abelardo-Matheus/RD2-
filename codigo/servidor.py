"""
servidor.py - Servidor de arquivos sobre UDP.

  python servidor.py                          (porta 5000, senha redes2, pasta "arquivos")
  python servidor.py --porta 5001 --atraso 60 (servidor "distante", para o mini-CDN)
"""
import argparse
import hashlib
import os

from protocolo import *

parser = argparse.ArgumentParser()
parser.add_argument("--porta", type=int, default=5000)
parser.add_argument("--senha", default="redes2")
parser.add_argument("--pasta", default="arquivos")
parser.add_argument("--atraso", type=float, default=0,
                    help="atraso extra (ms) em tudo que o servidor envia: simula distância")
args = parser.parse_args()
os.makedirs(args.pasta, exist_ok=True)

rede = Rede(criar_socket(args.porta), args.atraso)
logados = set()                 # endereços (IP, porta) que já fizeram login
print(f"Servidor na porta UDP {args.porta}, compartilhando a pasta '{args.pasta}'")


def simular_rede(pedido):
    """Usa o RTT e a perda que o cliente pediu (só nos testes de desempenho)."""
    rede.configurar(args.atraso + pedido.get("rtt", 0) / 2, pedido.get("perda", 0),
                    pedido.get("corromper", 0))


def enviar_para_cliente(cliente, pedido):                 # download
    caminho = os.path.join(args.pasta, os.path.basename(pedido["arquivo"]))
    if not os.path.isfile(caminho):
        raise FileNotFoundError(f"arquivo '{pedido['arquivo']}' não existe")
    with open(caminho, "rb") as f:
        dados = f.read()
    info = dict(tamanho=len(dados), sha256=hashlib.sha256(dados).hexdigest())
    simular_rede(pedido)
    # responde com tamanho e hash e espera o cliente dizer PRONTO
    pedir(rede, cliente, montar(OK, dados=em_json(info)), PRONTO)
    resumo = enviar_arquivo(rede, cliente, dados, pedido["janela"])
    print(f"  enviado: {pedido['arquivo']} | {resumo['tempo_s']:.2f} s | "
          f"retransmissões: {resumo['retransmissoes']} | RTT: {resumo['rtt_ms']:.1f} ms")


def receber_do_cliente(cliente, pedido):                  # upload
    simular_rede(pedido)
    dados, recebidos, resumo, _ = receber_arquivo(rede, cliente, pedido["tamanho"])
    hash_recebido = hashlib.sha256(dados).hexdigest()
    print(f"  SHA-256 original: {pedido['sha256']}")
    print(f"  SHA-256 recebido: {hash_recebido}")
    if hash_recebido != pedido["sha256"]:
        print("  ERRO: arquivo corrompido, não foi salvo")
        return
    with open(os.path.join(args.pasta, os.path.basename(pedido["arquivo"])), "wb") as f:
        f.write(dados)
    print(f"  recebido e salvo: {pedido['arquivo']} (integridade OK)")


while True:
    p, cliente = rede.receber(1.0)
    if p is None:
        continue
    try:
        if p.tipo == PING:                                  # mini-CDN mede o RTT
            rede.enviar(montar(PONG, p.seq), cliente)
        elif p.tipo == AUTH:
            if p.dados.decode() == args.senha:
                logados.add(cliente)
                rede.enviar(montar(OK), cliente)
                print(f"{cliente} fez login")
            else:
                rede.enviar(montar(ERRO, dados="senha incorreta".encode()), cliente)
                print(f"{cliente} errou a senha")
        elif cliente not in logados:
            rede.enviar(montar(ERRO, dados="faça login primeiro".encode()), cliente)
        elif p.tipo == LIST:
            lista = {nome: os.path.getsize(os.path.join(args.pasta, nome))
                     for nome in sorted(os.listdir(args.pasta))
                     if os.path.isfile(os.path.join(args.pasta, nome))}
            rede.enviar(montar(OK, dados=em_json(lista)), cliente)
        elif p.tipo == GET:
            pedido = de_json(p.dados)
            print(f"{cliente} pediu download de '{pedido['arquivo']}'")
            enviar_para_cliente(cliente, pedido)
        elif p.tipo == PUT:
            pedido = de_json(p.dados)
            print(f"{cliente} vai enviar '{pedido['arquivo']}'")
            receber_do_cliente(cliente, pedido)
    except Exception as erro:
        print(f"  ERRO: {erro}")
        rede.enviar(montar(ERRO, dados=str(erro).encode()), cliente)
    finally:
        rede.configurar(args.atraso)          # volta ao normal depois de cada pedido
