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
from cripto import Cifra, novo_nonce, prova_da_senha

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
parser.add_argument("--rapido", action="store_true",
                    help="estabelecimento rápido (QUIC): a senha vai junto com o pedido, sem o AUTH")
parser.add_argument("--cripto", action="store_true",
                    help="criptografia ponta a ponta (QUIC): dados cifrados e senha que não passa pela rede")
parser.add_argument("--painel", action="store_true", help="abre o painel web (mostra o upload ao vivo)")
args = parser.parse_args()
endereco_painel = None
if args.painel:
    import painel
    endereco_painel = painel.iniciar()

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
    inicio_conexao = time.time()
    cifra = None
    if args.cripto:      # QUIC: chave nova a cada conexão; a senha nunca viaja, só uma prova dela
        nonce = novo_nonce()
        cifra = Cifra(args.senha, nonce)
        print("Modo cifrado: os dados vão cifrados e a senha não passa pela rede.")
    elif args.rapido:    # QUIC: junta login e pedido na mesma mensagem (economiza 1 ida e volta)
        print("Modo rápido: a senha vai junto com o pedido (sem a ida e volta do login).")
    else:
        # com RTT simulado, manda o RTT junto para o servidor atrasar a resposta também
        login = em_json(dict(senha=args.senha, rtt=args.rtt)) if args.rtt else args.senha.encode()
        pedir(rede, servidor, montar(AUTH, dados=login), OK)
        print("Login feito.")
    if args.cripto:
        senha_junto = dict(cripto=dict(nonce=nonce.hex(), prova=prova_da_senha(args.senha, nonce)))
    else:
        senha_junto = dict(senha=args.senha) if args.rapido else {}

    def mostrar_conexao():
        idas = 1 if (args.rapido or args.cripto) else 2
        print(f"Conexão estabelecida em {(time.time() - inicio_conexao) * 1000:.0f} ms "
              f"({idas} ida{'s' if idas > 1 else ''} e volta{'s' if idas > 1 else ''}: "
              f"{'pedido com a prova da senha' if args.cripto else 'pedido com senha' if args.rapido else 'login + pedido'})")

    # 2) lista
    if args.comando == "list":
        resposta = pedir(rede, servidor, montar(LIST, dados=em_json(senha_junto) if senha_junto else b""), OK)
        mostrar_conexao()
        for nome, tamanho in de_json(resposta.dados).items():
            print(f"  {nome:<30} {tamanho:>12} bytes")

    # 3) download
    elif args.comando == "get":
        pedido = dict(arquivo=args.arquivo, janela=args.janela, rtt=args.rtt,
                      perda=args.perda, corromper=args.corromper, **senha_junto)
        resposta = pedir(rede, servidor, montar(GET, dados=em_json(pedido)), OK)
        mostrar_conexao()
        info = de_json(resposta.dados)
        if args.cripto and not info.get("cripto"):
            raise RuntimeError("o servidor não confirmou a criptografia (atualize o servidor.py)")
        print(f"Baixando '{args.arquivo}' ({info['tamanho']} bytes)...")
        inicio = time.time()
        dados, recebidos, resumo, fim = receber_arquivo(rede, servidor, info["tamanho"], cifra)
        os.makedirs("downloads", exist_ok=True)
        with open(os.path.join("downloads", os.path.basename(args.arquivo)), "wb") as f:
            f.write(dados)
        enviados = resumo["novos"] + resumo["retransmissoes"]
        perda = 100 * (1 - recebidos / enviados) if enviados else 0
        mostrar_resultado(len(dados), fim - inicio, resumo, perda,
                          info["sha256"], hashlib.sha256(dados).hexdigest())
        if cifra:
            print(f"criptografia     : dados chegaram cifrados e foram decifrados "
                  f"({cifra.rejeitados} pacotes com etiqueta inválida)")

    # 4) upload
    elif args.comando == "put":
        with open(args.arquivo, "rb") as f:
            dados = f.read()
        hash_original = hashlib.sha256(dados).hexdigest()
        pedido = dict(arquivo=os.path.basename(args.arquivo), tamanho=len(dados),
                      sha256=hash_original, rtt=args.rtt, perda=args.perda, **senha_junto)
        pedir(rede, servidor, montar(PUT, dados=em_json(pedido)), PRONTO)
        mostrar_conexao()
        print(f"Enviando '{args.arquivo}' ({len(dados)} bytes)...")
        resumo = enviar_arquivo(rede, servidor, dados, args.janela, cifra)
        enviados = resumo["novos"] + resumo["retransmissoes"]
        mostrar_resultado(len(dados), resumo["tempo_s"], resumo,
                          100 * resumo["retransmissoes"] / enviados if enviados else 0,
                          hash_original, None)
        if cifra:
            print("criptografia     : dados enviados CIFRADOS (exemplo do primeiro pacote):")
            cifra.mostrar_exemplo()

except FileNotFoundError as erro:
    print(f"ERRO: arquivo local não encontrado: {erro.filename}")
except (TimeoutError, RuntimeError) as erro:
    print(f"ERRO: {erro}")

if args.painel:
    try:
        input(f"\nPainel web em {endereco_painel} - aperte ENTER para fechar.")
    except EOFError:
        pass
