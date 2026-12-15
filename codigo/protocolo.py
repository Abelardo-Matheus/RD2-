"""
protocolo.py - Tudo o que o cliente e o servidor usam em comum.

  1) O cabeçalho dos pacotes (17 bytes)
  2) Rede: socket UDP que pode simular atraso (RTT) e perda de pacotes
  3) pedir(): mensagens de controle com retransmissão (login, lista, pedidos)
  4) enviar_arquivo() / receber_arquivo(): janela deslizante (Repetição Seletiva)
"""
import json
import random
import socket
import struct
import threading
import time
import zlib
from collections import deque, namedtuple

# =====================================================================
# 1) CABEÇALHO
#    tipo(1) | seq(4) | ack(4) | janela(2) | tamanho(2) | checksum(4) = 17 bytes
# =====================================================================
FORMATO = "!BIIHHI"                  # "!" = ordem de rede (big-endian)
TAM_CABECALHO = struct.calcsize(FORMATO)
MSS = 1400                           # bytes de dados por pacote

# tipos de mensagem
AUTH, LIST, GET, PUT, OK, ERRO, PRONTO, DATA, ACK, FIN, FIM, PING, PONG = range(1, 14)
NOMES = {1: "AUTH", 2: "LIST", 3: "GET", 4: "PUT", 5: "OK", 6: "ERRO", 7: "PRONTO",
         8: "DATA", 9: "ACK", 10: "FIN", 11: "FIM", 12: "PING", 13: "PONG"}

Pacote = namedtuple("Pacote", "tipo seq ack janela dados")


def montar(tipo, seq=0, ack=0, janela=0, dados=b""):
    """Cria um pacote: cabeçalho + dados. O checksum (CRC32) cobre tudo."""
    sem_soma = struct.pack(FORMATO, tipo, seq, ack, janela, len(dados), 0)
    soma = zlib.crc32(sem_soma + dados)
    return struct.pack(FORMATO, tipo, seq, ack, janela, len(dados), soma) + dados


def abrir(bytes_recebidos):
    """Lê um pacote. Devolve None se ele estiver corrompido."""
    if len(bytes_recebidos) < TAM_CABECALHO:
        return None
    tipo, seq, ack, janela, tamanho, soma = struct.unpack(FORMATO, bytes_recebidos[:TAM_CABECALHO])
    dados = bytes_recebidos[TAM_CABECALHO:]
    sem_soma = struct.pack(FORMATO, tipo, seq, ack, janela, tamanho, 0)
    if tamanho != len(dados) or zlib.crc32(sem_soma + dados) != soma:
        return None
    return Pacote(tipo, seq, ack, janela, dados)


def em_json(objeto):
    return json.dumps(objeto).encode()


def de_json(dados):
    return json.loads(dados.decode())


# =====================================================================
# 2) REDE (UDP + simulação de atraso e perda)
# =====================================================================
def criar_socket(porta=0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 * 1024 * 1024)   # cabe uma janela inteira
    if hasattr(socket, "SIO_UDP_CONNRESET"):        # só no Windows: evita erro falso
        s.ioctl(socket.SIO_UDP_CONNRESET, False)    # quando o outro lado já fechou
    s.bind(("0.0.0.0", porta))
    return s


class Rede:
    """Envia e recebe pacotes. Para os testes, simula uma rede ruim:
       - atraso: cada pacote espera 'atraso_ms' antes de sair (cada lado usa RTT/2)
       - perda: cada pacote é jogado fora com probabilidade 'perda'
       - corromper: cada pacote tem um byte trocado com probabilidade 'corromper'"""

    def __init__(self, sock, atraso_ms=0, perda=0.0, corromper=0.0):
        self.sock = sock
        self.corrompidos = 0                  # pacotes recebidos com checksum errado
        self.fila = deque()                   # pacotes esperando o atraso passar
        self.configurar(atraso_ms, perda, corromper)
        threading.Thread(target=self._despachar, daemon=True).start()

    def configurar(self, atraso_ms=0, perda=0.0, corromper=0.0):
        self.atraso, self.perda, self.corromper = atraso_ms / 1000, perda, corromper

    def enviar(self, pacote, destino):
        if random.random() < self.perda:
            return                                        # pacote "perdido"
        if random.random() < self.corromper:
            pacote = bytearray(pacote)
            pacote[random.randrange(len(pacote))] ^= 0xFF  # pacote "corrompido"
            pacote = bytes(pacote)
        if self.atraso == 0:
            try:
                self.sock.sendto(pacote, destino)
            except OSError:
                pass       # placa de rede ocupada: conta como pacote perdido (será reenviado)
        else:
            self.fila.append((time.time() + self.atraso, pacote, destino))

    def _despachar(self):
        """Thread que solta cada pacote atrasado na hora certa."""
        while True:
            if not self.fila:
                time.sleep(0.0005)
                continue
            hora, pacote, destino = self.fila[0]
            falta = hora - time.time()
            if falta > 0:
                time.sleep(min(falta, 0.001))
                continue
            self.fila.popleft()
            try:
                self.sock.sendto(pacote, destino)
            except OSError:
                pass

    def receber(self, espera):
        """Espera um pacote por até 'espera' segundos. Devolve (pacote, origem).
        Se não chegar nada (ou chegar corrompido), o pacote é None."""
        self.sock.settimeout(max(espera, 0.0001))
        try:
            bruto, origem = self.sock.recvfrom(65535)
        except (socket.timeout, BlockingIOError, ConnectionResetError):
            return None, None
        pacote = abrir(bruto)
        if pacote is None:
            self.corrompidos += 1
        return pacote, origem

    def esvaziar(self):
        """Espera os pacotes atrasados saírem (usado antes de encerrar)."""
        limite = time.time() + 3
        while self.fila and time.time() < limite:
            time.sleep(0.01)


# =====================================================================
# 3) MENSAGENS DE CONTROLE (envia, espera resposta, repete se precisar)
# =====================================================================
def pedir(rede, destino, pacote, resposta_esperada, tentativas=10, espera=1.0):
    for _ in range(tentativas):
        rede.enviar(pacote, destino)
        limite = time.time() + espera
        while time.time() < limite:
            p, _ = rede.receber(limite - time.time())
            if p is None:
                continue
            if p.tipo == ERRO:
                raise RuntimeError(p.dados.decode())
            if p.tipo == resposta_esperada:
                return p
    raise TimeoutError("sem resposta do outro lado (falha de comunicação)")


# =====================================================================
# 4) TRANSFERÊNCIA CONFIÁVEL - janela deslizante com Repetição Seletiva
# =====================================================================
# Números ao vivo de quem está enviando, lidos pelo painel web (painel.py).
# A cada atualização é criado um dicionário novo, então o painel nunca lê um pela metade.
painel_dados = {"estado": "esperando uma transferência"}


def enviar_arquivo(rede, destino, dados, janela, cifra=None):
    """Envia 'dados' em pacotes de MSS bytes.
    - manda até 'janela' pacotes sem esperar confirmação;
    - cada pacote tem seu próprio cronômetro;
    - se um pacote não for confirmado dentro do timeout (RTO), só ele é reenviado."""
    total = (len(dados) + MSS - 1) // MSS          # quantidade de pacotes
    confirmado = [False] * total
    enviado_em = {}                                # seq -> hora do envio (ainda sem ACK)
    reenviados = set()
    base = proximo = 0                             # base = 1º pacote ainda sem ACK
    rtt = None                                     # RTT médio medido
    rto = 1.0                                      # timeout (começa em 1 s)
    novos = retransmissoes = 0
    inicio = ultima_verificacao = time.time()
    historico, ultimo_painel, base_anterior = [], inicio, 0   # para o painel web

    def atualizar_painel(estado):
        nonlocal ultimo_painel, base_anterior
        global painel_dados
        agora = time.time()
        intervalo = max(agora - ultimo_painel, 1e-6)
        vazao = (base - base_anterior) * MSS * 8 / intervalo / 1e6       # Mbps neste instante
        ultimo_painel, base_anterior = agora, base
        historico.append([round(agora - inicio, 2), round(vazao, 2), round((rtt or 0) * 1000, 1)])
        painel_dados = dict(
            estado=estado, tempo_s=round(agora - inicio, 1), progresso=round(100 * base / total, 1),
            rtt_ms=round((rtt or 0) * 1000, 1), rto_ms=round(rto * 1000, 1),
            vazao_mbps=round(vazao, 2),
            vazao_media_mbps=round(base * MSS * 8 / max(agora - inicio, 1e-6) / 1e6, 2),
            perdas=len(reenviados),                              # pacotes diferentes dados como perdidos
            retransmissoes=retransmissoes,
            taxa_retransmissao=round(100 * retransmissoes / max(novos + retransmissoes, 1), 2),
            janela=janela, no_ar=len(enviado_em),               # janela máxima e pacotes sem ACK agora
            enviados=novos + retransmissoes, total=total, historico=historico[-300:])

    def mandar(seq):
        pedaco = dados[seq * MSS:(seq + 1) * MSS]
        if cifra is not None:                      # extra: criptografia ponta a ponta (cripto.py)
            pedaco = cifra.cifrar(seq, pedaco)
        rede.enviar(montar(DATA, seq, 0, janela, pedaco), destino)
        enviado_em[seq] = time.time()

    def confirmar(seq):
        nonlocal rtt, rto
        if seq >= total or confirmado[seq]:
            return
        confirmado[seq] = True
        hora = enviado_em.pop(seq, None)
        if hora is not None and seq not in reenviados:      # mede o RTT (só de pacote
            amostra = time.time() - hora                     # que não foi reenviado)
            rtt = amostra if rtt is None else 0.875 * rtt + 0.125 * amostra
            rto = max(2 * rtt, 0.05)                         # timeout = 2 x RTT

    while base < total:
        # 1) enche a janela
        while proximo < total and proximo < base + janela:
            mandar(proximo)
            proximo += 1
            novos += 1

        # 2) lê os ACKs que chegaram
        p, _ = rede.receber(0.005)
        while p is not None:
            if p.tipo == ACK:
                confirmar(p.seq)                     # ACK seletivo: "recebi o pacote seq"
                for s in range(base, min(p.ack, total)):
                    confirmar(s)                     # ACK cumulativo: "tenho tudo antes de ack"
            p, _ = rede.receber(0)

        # 3) anda com a janela
        while base < total and confirmado[base]:
            base += 1

        # 4) reenvia os pacotes cujo cronômetro estourou
        agora = time.time()
        if agora - ultimo_painel > 0.25:
            atualizar_painel("enviando")
        if agora - ultima_verificacao > 0.01:
            ultima_verificacao = agora
            for seq in [s for s, t in enviado_em.items() if agora - t > rto]:
                mandar(seq)
                reenviados.add(seq)
                retransmissoes += 1

    atualizar_painel("concluído")
    # 5) fim: avisa com FIN (levando as estatísticas) até receber FIM
    resumo = dict(novos=novos, retransmissoes=retransmissoes,
                  rtt_ms=(rtt or 0) * 1000, tempo_s=time.time() - inicio)
    fin = montar(FIN, total, dados=em_json(resumo))
    for _ in range(20):
        rede.enviar(fin, destino)
        limite = time.time() + max(rto, 0.3)
        while time.time() < limite:
            p, _ = rede.receber(limite - time.time())
            if p is not None and p.tipo == FIM:
                rede.esvaziar()
                return resumo
    return resumo


def receber_arquivo(rede, destino, tamanho, cifra=None):
    """Recebe um arquivo de 'tamanho' bytes.
    - guarda cada pacote na posição certa (mesmo fora de ordem);
    - responde cada DATA com um ACK;
    - só termina quando tem todos os pacotes e chega o FIN."""
    total = (tamanho + MSS - 1) // MSS
    partes = [None] * total
    esperado = 0                     # próximo pacote que falta (tudo antes dele já chegou)
    recebidos = 0
    rede.enviar(montar(PRONTO), destino)                 # "pode mandar!"
    ultimo_pacote = time.time()

    while True:
        p, _ = rede.receber(0.5)
        if p is None:
            if recebidos == 0:
                rede.enviar(montar(PRONTO), destino)     # o PRONTO pode ter se perdido
            if time.time() - ultimo_pacote > 30:
                raise TimeoutError("o outro lado parou de enviar (falha de comunicação)")
            continue
        ultimo_pacote = time.time()

        if p.tipo == DATA and p.seq < total:
            dados = p.dados
            if cifra is not None:                  # extra: criptografia ponta a ponta (cripto.py)
                dados = cifra.decifrar(p.seq, dados)
                if dados is None:                  # etiqueta não confere: descarta, sem ACK
                    continue
            recebidos += 1
            if partes[p.seq] is None:
                partes[p.seq] = dados
            while esperado < total and partes[esperado] is not None:
                esperado += 1
            rede.enviar(montar(ACK, p.seq, esperado), destino)

        elif p.tipo == ERRO:
            raise RuntimeError(p.dados.decode())

        elif p.tipo == FIN and esperado == total:
            hora_fim = time.time()
            resumo = de_json(p.dados)
            rede.enviar(montar(FIM), destino)
            # fica 1 s atento: se o FIM se perder, o outro lado manda FIN de novo
            limite = time.time() + 1.0
            while time.time() < limite:
                q, _ = rede.receber(limite - time.time())
                if q is not None and q.tipo == FIN:
                    rede.enviar(montar(FIM), destino)
            rede.esvaziar()
            return b"".join(partes), recebidos, resumo, hora_fim
