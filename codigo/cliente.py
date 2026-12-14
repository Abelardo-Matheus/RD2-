"""
cliente.py - Cliente do protocolo.

  python cliente.py list                          lista os arquivos do servidor
  python cliente.py get teste80MB.bin             download
  python cliente.py put meu_arquivo.pdf           upload
  python cliente.py --servidores 192.168.0.10:5000,192.168.0.20:5000 get teste80MB.bin
        (mini-CDN: mede o RTT dos servidores e usa o mais rápido)
  python cliente.py --rtt 100 --perda 0.05 get teste80MB.bin
        (simula uma rede com RTT de 100 ms e 5% de perda)
"""
import argparse
import csv
import hashlib
import os
import socket
import time

from protocolo import *

parser = argparse.ArgumentParser()
parser.add_argument("comando", choices=["list", "get", "put"])
parser.add_argument("arquivo", nargs="?")
parser.add_argument("--servidores", default="127.0.0.1:5000")
parser.add_argument("--senha", default="redes2")
parser.add_argument("--janela", type=int, default=256, help="tamanho da janela (1 = stop-and-wait)")
parser.add_argument("--rtt", type=float, default=0, help="RTT simulado em ms")
parser.add_argument("--perda", type=float, default=0, help="perda simulada (0.05 = 5%%)")
parser.add_argument("--corromper", type=float, default=0, help="corrupção simulada (0.01 = 1%%)")
parser.add_argument("--csv", default="", help="arquivo onde salvar os resultados")
parser.add_argument("--cenario", default="")
args = parser.parse_args()

rede = Rede(criar_socket(), args.rtt / 2, args.perda, args.corromper)


def medir_rtt(servidor, numero, vezes=5):
    """Manda PINGs e devolve o RTT médio em ms (None se o servidor não responder)."""
    tempos = []
    for i in range(vezes):
        seq = numero * 100 + i                      # número único para cada servidor e PING
        inicio = time.time()
        rede.enviar(montar(PING, seq), servidor)
        limite = inicio + 1.0
        while time.time() < limite:
            p, _ = rede.receber(limite - time.time())
            if p is not None and p.tipo == PONG and p.seq == seq:
                tempos.append((time.time() - inicio) * 1000)
                break
    return sum(tempos) / len(tempos) if tempos else None


def escolher_servidor():
    """Mini-CDN: escolhe o servidor com menor RTT."""
    lista = []
    for texto in args.servidores.split(","):
        ip, porta = texto.strip().rsplit(":", 1)
        lista.append((socket.gethostbyname(ip), int(porta)))
    if len(lista) == 1:
        return lista[0]
    rtts = {}
    for numero, servidor in enumerate(lista):
        rtts[servidor] = medir_rtt(servidor, numero)
        texto = "não respondeu" if rtts[servidor] is None else f"{rtts[servidor]:.2f} ms"
        print(f"RTT para {servidor[0]}:{servidor[1]} = {texto}")
    vivos = {s: r for s, r in rtts.items() if r is not None}
    if not vivos:
        raise TimeoutError("nenhum servidor respondeu")
    melhor = min(vivos, key=vivos.get)
    print(f"Servidor escolhido: {melhor[0]}:{melhor[1]} (menor RTT)")
    return melhor


def mostrar_resultado(tamanho, tempo, resumo, perda, hash_original, hash_recebido):
    vazao = tamanho * 8 / tempo / 1e6
    print("\n------------------- RESULTADO -------------------")
    print(f"tamanho          : {tamanho / 1e6:.1f} MB")
    print(f"tempo            : {tempo:.2f} s")
    print(f"vazão            : {vazao:.2f} Mbps")
    print(f"RTT medido       : {resumo['rtt_ms']:.1f} ms")
    print(f"retransmissões   : {resumo['retransmissoes']} (pacotes novos: {resumo['novos']})")
    print(f"perda medida     : {perda:.2f} %")
    print(f"corrompidos      : {rede.corrompidos} pacotes descartados pelo checksum")
    print(f"SHA-256 original : {hash_original}")
    if hash_recebido is None:      # upload: quem confere é o servidor
        print("SHA-256 recebido : conferido pelo servidor (veja a tela do servidor)")
    else:
        print(f"SHA-256 recebido : {hash_recebido}")
        print("integridade      : " + ("OK" if hash_original == hash_recebido else "FALHOU!"))
    print("-------------------------------------------------")
    if args.csv:
        novo = not os.path.exists(args.csv)
        with open(args.csv, "a", newline="") as f:
            w = csv.writer(f)
            if novo:
                w.writerow(["cenario", "rtt_ms", "perda", "janela", "operacao", "bytes", "tempo_s",
                            "vazao_mbps", "rtt_medido_ms", "novos", "retransmissoes",
                            "perda_medida_pct", "integridade_ok"])
            w.writerow([args.cenario, args.rtt, args.perda, args.janela, args.comando, tamanho,
                        f"{tempo:.3f}", f"{vazao:.3f}", f"{resumo['rtt_ms']:.2f}", resumo["novos"],
                        resumo["retransmissoes"], f"{perda:.3f}", hash_original == hash_recebido])


try:
    servidor = escolher_servidor()

    # 1) login
    pedir(rede, servidor, montar(AUTH, dados=args.senha.encode()), OK)
    print("Login feito.")

    # 2) lista
    if args.comando == "list":
        resposta = pedir(rede, servidor, montar(LIST), OK)
        for nome, tamanho in de_json(resposta.dados).items():
            print(f"  {nome:<30} {tamanho:>12} bytes")

    # 3) download
    elif args.comando == "get":
        pedido = dict(arquivo=args.arquivo, janela=args.janela, rtt=args.rtt,
                      perda=args.perda, corromper=args.corromper)
        resposta = pedir(rede, servidor, montar(GET, dados=em_json(pedido)), OK)
        info = de_json(resposta.dados)
        print(f"Baixando '{args.arquivo}' ({info['tamanho']} bytes)...")
        inicio = time.time()
        dados, recebidos, resumo, fim = receber_arquivo(rede, servidor, info["tamanho"])
        os.makedirs("downloads", exist_ok=True)
        with open(os.path.join("downloads", os.path.basename(args.arquivo)), "wb") as f:
            f.write(dados)
        enviados = resumo["novos"] + resumo["retransmissoes"]
        perda = 100 * (1 - recebidos / enviados) if enviados else 0
        mostrar_resultado(len(dados), fim - inicio, resumo, perda,
                          info["sha256"], hashlib.sha256(dados).hexdigest())

    # 4) upload
    elif args.comando == "put":
        with open(args.arquivo, "rb") as f:
            dados = f.read()
        hash_original = hashlib.sha256(dados).hexdigest()
        pedido = dict(arquivo=os.path.basename(args.arquivo), tamanho=len(dados),
                      sha256=hash_original, rtt=args.rtt, perda=args.perda)
        pedir(rede, servidor, montar(PUT, dados=em_json(pedido)), PRONTO)
        print(f"Enviando '{args.arquivo}' ({len(dados)} bytes)...")
        resumo = enviar_arquivo(rede, servidor, dados, args.janela)
        enviados = resumo["novos"] + resumo["retransmissoes"]
        mostrar_resultado(len(dados), resumo["tempo_s"], resumo,
                          100 * resumo["retransmissoes"] / enviados if enviados else 0,
                          hash_original, None)

except FileNotFoundError as erro:
    print(f"ERRO: arquivo local não encontrado: {erro.filename}")
except (TimeoutError, RuntimeError) as erro:
    print(f"ERRO: {erro}")
