"""
servidor.py - Servidor de arquivos sobre UDP.

  python servidor.py                          (porta 5000, senha redes2, pasta "arquivos")
  python servidor.py --porta 5001 --atraso 60 (servidor "distante", para o mini-CDN)
  python servidor.py --painel                 (abre o painel web em http://localhost:8080)
"""
import argparse
import hashlib
import os
import sys

from protocolo import *
from cripto import Cifra, prova_confere

parser = argparse.ArgumentParser()
parser.add_argument("--porta", type=int, default=5000)
parser.add_argument("--senha", default="redes2")
parser.add_argument("--pasta", default="arquivos")
parser.add_argument("--atraso", type=float, default=0,
                    help="atraso extra (ms) em tudo que o servidor envia: simula distância")
parser.add_argument("--painel", action="store_true", help="abre o painel web (http://localhost:8080)")
args = parser.parse_args()
os.makedirs(args.pasta, exist_ok=True)

try:
    rede = Rede(criar_socket(args.porta), args.atraso)
except OSError:
    sys.exit(f"ERRO: a porta UDP {args.porta} já está em uso (outro servidor aberto?).\n"
             f"Feche a outra janela do servidor ou use outra porta: python servidor.py --porta 5001")
if args.painel:                 # o painel só abre depois que o servidor conseguiu a porta
    import painel
    painel.iniciar()
logados = set()                 # endereços (IP, porta) que já fizeram login
print(f"Servidor na porta UDP {args.porta}, compartilhando a pasta '{args.pasta}'")


def login_rapido(p, cliente):
    """Estabelecimento rápido (inspirado no QUIC): o cliente pode mandar a senha JUNTO com o
    pedido (LIST, GET ou PUT), sem a ida e volta do AUTH. Senha errada vira mensagem de ERRO."""
    if p.tipo in (LIST, GET, PUT) and p.dados.startswith(b"{"):
        pedido = de_json(p.dados)
        senha = pedido.get("senha")
        if "cripto" in pedido:          # modo cifrado: em vez da senha, vem só uma prova dela
            nonce = bytes.fromhex(pedido["cripto"]["nonce"])
            if not prova_confere(args.senha, nonce, pedido["cripto"]["prova"]):
                raise PermissionError("senha incorreta")
            if cliente not in logados:
                logados.add(cliente)
                print(f"{cliente} entrou pelo modo cifrado (a senha não passou pela rede)")
        elif senha is not None:
            if senha != args.senha:
                raise PermissionError("senha incorreta")
            if cliente not in logados:
                logados.add(cliente)
                print(f"{cliente} entrou pelo modo rápido (senha junto com o pedido)")


def cifra_do_pedido(pedido):
    """Extra (QUIC): se o cliente pediu criptografia, cria a cifra com a chave desta sessão."""
    if "cripto" not in pedido:
        return None
    return Cifra(args.senha, bytes.fromhex(pedido["cripto"]["nonce"]))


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
    cifra = cifra_do_pedido(pedido)
    if cifra:
        info["cripto"] = True                  # confirma ao cliente que os dados irão cifrados
    simular_rede(pedido)
    # responde com tamanho e hash e espera o cliente dizer PRONTO
    pedir(rede, cliente, montar(OK, dados=em_json(info)), PRONTO)
    resumo = enviar_arquivo(rede, cliente, dados, pedido["janela"], cifra)
    if cifra:
        print("  dados enviados CIFRADOS (exemplo do primeiro pacote):")
        cifra.mostrar_exemplo()
    print(f"  enviado: {pedido['arquivo']} | {resumo['tempo_s']:.2f} s | "
          f"retransmissões: {resumo['retransmissoes']} | RTT: {resumo['rtt_ms']:.1f} ms")


def receber_do_cliente(cliente, pedido):                  # upload
    simular_rede(pedido)
    cifra = cifra_do_pedido(pedido)
    dados, recebidos, resumo, _ = receber_arquivo(rede, cliente, pedido["tamanho"], cifra)
    if cifra:
        print(f"  dados recebidos cifrados e decifrados ({cifra.rejeitados} pacotes com etiqueta inválida)")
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
        login_rapido(p, cliente)
        if p.tipo == PING:                                  # mini-CDN mede o RTT
            rede.enviar(montar(PONG, p.seq), cliente)
        elif p.tipo == AUTH:
            texto = p.dados.decode()
            if texto.startswith("{"):          # login com RTT simulado: {"senha": ..., "rtt": ...}
                info = de_json(p.dados)
                simular_rede(info)
                texto = info.get("senha", "")
            if texto == args.senha:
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
