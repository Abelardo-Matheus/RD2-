"""
testar_tudo.py - Roda TODOS os testes pedidos no enunciado e salva os resultados.

  python testar_tudo.py                        (completo: ~25-30 min)
  python testar_tudo.py --repeticoes 1         (mais rápido: ~10 min)
  python testar_tudo.py --cdn-remoto 192.168.43.20:5000
        (mini-CDN com um servidor rodando em OUTRO computador)
  python testar_tudo.py --dois-pcs              (é o que o EXECUTAR.cmd usa)
  python testar_tudo.py --dois-pcs --so-cdn-e-graficos   (refaz só o mini-CDN e os gráficos)
        Rode nos DOIS computadores. Eles se encontram sozinhos na rede:
        o PRIMEIRO aberto vira o servidor B; o SEGUNDO roda todos os testes.

Os resultados ficam em  ..\\resultados_meu_pc\\<data_hora>\\  :
  RESUMO_DOS_TESTES.md   tabela de tudo o que foi testado e os números
  resultados.csv         números dos 4 cenários
  resultados_janela.csv  teste de tamanho de janela
  grafico_*.png          gráficos (precisa do matplotlib)
  capturas\\             arquivos .pcapng (se o Wireshark estiver instalado)
  logs\\                 a saída completa de cada comando
"""
import argparse
import csv
import datetime
import os
import json
import platform
import queue
import random
import re
import socket
import shutil
import subprocess
import sys
import textwrap
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(AQUI)
PY = sys.executable
AMBIENTE = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")

parser = argparse.ArgumentParser()
parser.add_argument("--repeticoes", type=int, default=3)
parser.add_argument("--cdn-remoto", default="", help="IP:PORTA de um servidor em outro computador")
parser.add_argument("--mb", type=int, default=80, help="tamanho do arquivo de teste (MB)")
parser.add_argument("--dois-pcs", action="store_true", help="modo automático com dois computadores")
parser.add_argument("--so-cdn-e-graficos", action="store_true",
                    help="refaz só o mini-CDN e os gráficos na última pasta de resultados")
parser.add_argument("--so-capturas", action="store_true",
                    help="refaz só as capturas do Wireshark na última pasta de resultados")
parser.add_argument("--abrir-wireshark", action="store_true",
                    help="depois de capturar, instala o dissector e abre a captura completa no Wireshark")
parser.add_argument("--sem-capturas", action="store_true", help="não grava as capturas do Wireshark")
parser.add_argument("--sem-graficos", action="store_true", help="não gera os gráficos (use --so-graficos depois)")
parser.add_argument("--so-graficos", action="store_true", help="só gera os gráficos dos últimos resultados")
parser.add_argument("--pausar", action="store_true", help="espera ENTER antes de cada passo")
parser.add_argument("--sem-detalhes", action="store_true", help="não mostra a saída do cliente na tela")
parser.add_argument("ip_do_outro", nargs="?", default="", help="(opcional) IP do outro computador")
args = parser.parse_args()
PORTA_DESCOBERTA = 5098
NUM_PASSO = [0]


def passo(nome, explicacao):
    """Mostra na tela qual passo vai rodar e o que ele faz (e espera ENTER com --pausar)."""
    NUM_PASSO[0] += 1
    print("\n" + "-" * 70, flush=True)
    print(f" PASSO {NUM_PASSO[0]} | {nome}")
    print("-" * 70)
    for linha in textwrap.wrap(explicacao, 66, initial_indent=" O que faz: ", subsequent_indent="            "):
        print(linha)
    if args.pausar:
        try:
            input(" [ENTER] para executar este passo... ")
        except EOFError:
            pass
    sys.stdout.flush()


def criar_arquivo(nome, tamanho):
    """Cria o arquivo de teste. O conteúdo é sempre o mesmo (semente fixa), então os
    dois computadores têm o MESMO arquivo, com o mesmo SHA-256 (conteúdo replicado, como numa CDN)."""
    caminho = os.path.join(AQUI, "arquivos", nome)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    if not os.path.exists(caminho) or os.path.getsize(caminho) != tamanho:
        with open(caminho, "wb") as f:
            f.write(random.Random(tamanho).randbytes(tamanho))
        print(f"  criado arquivos/{nome}")


def meu_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))          # não envia nada; só descobre a placa de rede usada
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def encontrar_o_outro_pc():
    """Fica anunciando 'estou aqui' na rede até achar o outro computador.
    Devolve (ip_do_outro, papel) onde papel é 'testador' ou 'servidor'."""
    eu = dict(tp="rc2", id=random.getrandbits(32), inicio=time.time())
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        s.bind(("0.0.0.0", PORTA_DESCOBERTA))
    except OSError:
        sys.exit("A porta 5098 já está em uso: feche a outra janela do EXECUTAR.cmd neste computador.")
    s.settimeout(1.0)
    print(f"\nEste computador: {platform.node()}  IP {meu_ip()}")
    print("Procurando o outro computador na rede... (abra o EXECUTAR.cmd no outro PC)")
    ultimo_aviso = time.time()
    while True:
        msg = json.dumps(eu).encode()
        rede_local = meu_ip().rsplit(".", 1)[0] + ".255"     # ex.: 192.168.0.255
        for destino in ["255.255.255.255", rede_local] + ([args.ip_do_outro] if args.ip_do_outro else []):
            try:
                s.sendto(msg, (destino, PORTA_DESCOBERTA))
            except OSError:
                pass
        try:
            dados, (ip, _) = s.recvfrom(2048)
            outro = json.loads(dados.decode())
        except (socket.timeout, ValueError, ConnectionResetError):
            outro = None
        if outro and outro.get("tp") == "rc2" and outro.get("id") != eu["id"] and "inicio" in outro:
            for _ in range(3):                               # garante que o outro também me ache
                s.sendto(json.dumps(eu).encode(), (ip, PORTA_DESCOBERTA))
            s.close()
            # quem foi aberto por ÚLTIMO roda os testes (é o PC que você está olhando)
            ultimo = (eu["inicio"], eu["id"]) > (outro["inicio"], outro["id"])
            return ip, ("testador" if ultimo else "servidor")
        if time.time() - ultimo_aviso > 20:
            ultimo_aviso = time.time()
            print(f"  ainda procurando... A rede pode estar bloqueando o broadcast: feche e abra o\n"
                  f"  EXECUTAR.cmd no OUTRO PC e digite lá o IP deste computador: {meu_ip()}")


def avisar_fim(ip):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for _ in range(5):
        s.sendto(json.dumps(dict(tp="rc2", fim=True)).encode(), (ip, PORTA_DESCOBERTA))
        time.sleep(0.2)


def modo_servidor_parceiro(ip_testador):
    """PC que foi aberto primeiro: vira o 'servidor B' do mini-CDN e espera o fim dos testes."""
    criar_arquivo(f"teste{args.mb}MB.bin", args.mb * 1_000_000)
    criar_arquivo("teste1MB.bin", 1_000_000)
    print(f"\nConectado com {ip_testador}!")
    args.pausar = False                      # o servidor B não pode ficar parado esperando ENTER
    passo("Ser o servidor B do mini-CDN",
          "abre o servidor.py na porta 5000. Abaixo aparece cada pedido que chega do outro PC "
          "(login, download). Esta janela só espera; os testes rodam no outro computador.")
    print("ESTE computador é o SERVIDOR B do mini-CDN (porta 5000).")
    print("Os testes estão rodando no OUTRO computador. NÃO feche esta janela até ele terminar.\n")
    serv = subprocess.Popen([PY, "servidor.py", "--porta", "5000"], env=AMBIENTE)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", PORTA_DESCOBERTA))
    s.settimeout(2.0)
    try:
        while serv.poll() is None:
            try:
                dados, _ = s.recvfrom(2048)
                if json.loads(dados.decode()).get("fim"):
                    print("\nO outro computador terminou os testes. Pode fechar esta janela.")
                    break
            except (socket.timeout, ValueError, ConnectionResetError):
                pass
    finally:
        serv.terminate()


if args.dois_pcs:
    passo("Encontrar o outro computador na rede",
          "os dois PCs anunciam 'estou aqui' por broadcast UDP na porta 5098 até se acharem. "
          "O PC aberto primeiro vira o SERVIDOR B do mini-CDN; o aberto por último roda os testes.")
    ip_outro, papel = encontrar_o_outro_pc()
    if papel == "servidor":
        modo_servidor_parceiro(ip_outro)
        sys.exit(3)                          # 3 = este PC foi o servidor B (o EXECUTAR.cmd usa isso)
    print(f"\nConectado com {ip_outro}! ESTE computador vai rodar todos os testes.")
    args.cdn_remoto = f"{ip_outro}:5000"

PORTA_A, PORTA_B = 5100, 5101            # portas próprias (não atrapalham um servidor seu na 5000)
SERV_A = f"127.0.0.1:{PORTA_A}"
SERV_B = f"127.0.0.1:{PORTA_B}"
ARQ = f"teste{args.mb}MB.bin"

BASE_RESULTADOS = os.path.abspath(os.path.join(AQUI, "..", "resultados_meu_pc"))
if args.so_cdn_e_graficos or args.so_capturas or args.so_graficos:
    anteriores = sorted(d for d in os.listdir(BASE_RESULTADOS)
                        if os.path.exists(os.path.join(BASE_RESULTADOS, d, "resultados.csv"))) \
        if os.path.isdir(BASE_RESULTADOS) else []
    if not anteriores:
        sys.exit("Não achei resultados anteriores: rode primeiro o EXECUTAR.cmd completo.")
    pasta = os.path.join(BASE_RESULTADOS, anteriores[-1])
else:
    pasta = os.path.join(BASE_RESULTADOS, datetime.datetime.now().strftime("%Y-%m-%d_%H%M"))
LOGS = os.path.join(pasta, "logs")
CAPS = os.path.join(pasta, "capturas")
os.makedirs(LOGS, exist_ok=True)
resumo = []          # linhas do RESUMO_DOS_TESTES.md
checklist = []       # (requisito, ok, detalhe)
servidores = []


def titulo(texto):
    print("\n" + "=" * 70 + f"\n {texto}\n" + "=" * 70, flush=True)


def cliente(nome_log, *parametros, servidor=SERV_A):
    """Roda o cliente mostrando o comando e a saída na tela; salva tudo em logs/ e devolve o texto."""
    cmd = [PY, "cliente.py", "--servidores", servidor, *parametros]
    print(f"\n  > python {' '.join(cmd[1:])}", flush=True)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=AMBIENTE)
    fila = queue.Queue()

    def ler():
        for linha in iter(p.stdout.readline, b""):
            fila.put(linha)
        fila.put(None)
    threading.Thread(target=ler, daemon=True).start()
    linhas, inicio, ultimo = [], time.time(), time.time()
    while True:
        try:
            linha = fila.get(timeout=1)
        except queue.Empty:
            if time.time() - ultimo >= 15:              # transferência longa: mostra que está vivo
                print(f"    | ... transferindo ({time.time() - inicio:.0f} s)", flush=True)
                ultimo = time.time()
            continue
        if linha is None:
            break
        texto = linha.decode("utf-8", errors="replace").rstrip()
        linhas.append(texto)
        ultimo = time.time()
        if not args.sem_detalhes:
            print("    | " + texto, flush=True)
    p.wait()
    saida = "\n".join(linhas) + "\n"
    with open(os.path.join(LOGS, nome_log + ".txt"), "w", encoding="utf-8") as f:
        f.write("> python " + " ".join(cmd[1:]) + "\n\n" + saida)
    return saida


def valor(padrao, texto, tipo=float):
    achou = re.search(padrao, texto)
    return tipo(achou.group(1)) if achou else None


def iniciar_servidor(porta, *extra):
    log = open(os.path.join(LOGS, f"servidor_{porta}.txt"), "a", encoding="utf-8")
    p = subprocess.Popen([PY, "servidor.py", "--porta", str(porta), *extra], stdout=log,
                         stderr=subprocess.STDOUT, env=AMBIENTE)
    time.sleep(1.5)
    if p.poll() is not None:
        sys.exit(f"\nNão consegui abrir o servidor na porta {porta}. Feche outros servidores e tente de novo.")
    servidores.append(p)
    print(f"  servidor aberto na porta UDP {porta}{''.join(' ' + e for e in extra)} "
          f"(registro em logs/servidor_{porta}.txt)", flush=True)
    return p


def marcar(requisito, ok, detalhe):
    checklist.append((requisito, ok, detalhe))
    print(f"  [{'OK' if ok else 'FALHOU'}] {requisito}: {detalhe}", flush=True)


# ------------------------------------------------------------------ captura (Wireshark)
DUMPCAP = shutil.which("dumpcap") or next((c for c in [r"C:\Program Files\Wireshark\dumpcap.exe",
                                                         r"C:\Program Files (x86)\Wireshark\dumpcap.exe",
                                                         "/usr/bin/dumpcap"] if os.path.exists(c)), None)
INTERFACE = None
if DUMPCAP:
    try:
        lista = subprocess.run([DUMPCAP, "-D"], capture_output=True, text=True, timeout=20).stdout
        for linha in lista.splitlines():
            if "loopback" in linha.lower() or linha.split(". ", 1)[-1].startswith("lo"):
                INTERFACE = linha.split(". ", 1)[1].split(" ")[0]
                break
    except Exception:
        INTERFACE = None


def capturar(nome, segundos, acao):
    """Grava os pacotes enquanto 'acao()' roda (só se o Wireshark estiver instalado)."""
    if not (DUMPCAP and INTERFACE):
        acao()
        return None
    os.makedirs(CAPS, exist_ok=True)
    destino = os.path.join(CAPS, nome + ".pcapng")
    print(f"  gravando os pacotes UDP das portas {PORTA_A} e {PORTA_B} por {segundos} s em capturas/{nome}.pcapng",
          flush=True)
    cap = subprocess.Popen([DUMPCAP, "-i", INTERFACE, "-f", f"udp port {PORTA_A} or udp port {PORTA_B}",
                            "-a", f"duration:{segundos}", "-w", destino, "-q"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    acao()
    print("  esperando a gravação terminar...", flush=True)
    cap.wait()
    return destino if os.path.exists(destino) and os.path.getsize(destino) > 200 else None


CENARIOS = [(1, 25, 0.0), (2, 100, 0.0), (3, 100, 0.05), (4, 400, 0.05)]


def salvar_cdn(cdn):
    with open(os.path.join(pasta, "resultados_cdn.json"), "w", encoding="utf-8") as f:
        json.dump(cdn, f)


def ler_cdn(pasta):
    """Números do mini-CDN: do resultados_cdn.json ou, em resultados antigos, do RESUMO_DOS_TESTES.md."""
    arquivo = os.path.join(pasta, "resultados_cdn.json")
    if os.path.exists(arquivo):
        return json.load(open(arquivo, encoding="utf-8"))
    texto = open(os.path.join(pasta, "RESUMO_DOS_TESTES.md"), encoding="utf-8").read()
    achar = lambda padrao: float(re.search(padrao, texto).group(1)) if re.search(padrao, texto) else 0
    return dict(vazao_A=achar(r"Só servidor A: ([\d.]+)"), vazao_B=achar(r"só servidor B: ([\d.]+)"),
                vazao_auto=achar(r"escolha automática: ([\d.]+)"))


def gerar_graficos(pasta, cdn):
    """Desenha os 3 gráficos a partir dos CSVs da pasta. Devolve (ok, detalhe)."""
    linhas = list(csv.DictReader(open(os.path.join(pasta, "resultados.csv"), encoding="utf-8")))
    jan = list(csv.DictReader(open(os.path.join(pasta, "resultados_janela.csv"), encoding="utf-8")))
    vz = {(int(l["janela"]), int(l["cenario"])): float(l["vazao_mbps"]) for l in jan}
    repeticoes = sum(1 for l in linhas if l["cenario"] == "1") or 1

    def media(c, coluna):
        v = [float(l[coluna]) for l in linhas if l["cenario"] == str(c)]
        return sum(v) / len(v) if v else 0
    cenarios = CENARIOS
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        print("  instalando o matplotlib (só para os gráficos)...")
        subprocess.run([PY, "-m", "pip", "install", "--user", "matplotlib"], env=AMBIENTE)
        import importlib
        import site
        site.addsitedir(site.getusersitepackages())       # enxerga o pacote recém-instalado
        importlib.invalidate_caches()
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        nomes = [f"C{n}\n{rtt} ms / {p:.0%}" for n, rtt, p in cenarios]
        fig, eixos = plt.subplots(2, 2, figsize=(10, 7))
        for eixo, (col, tit) in zip(eixos.flat, [("vazao_mbps", "Vazão (Mbps)"), ("rtt_medido_ms", "RTT medido (ms)"),
                                                 ("perda_medida_pct", "Perda medida (%)"),
                                                 ("retransmissoes", "Retransmissões")]):
            vals = [media(n, col) for n, _, _ in cenarios]
            eixo.bar(nomes, vals, color="#3b6ea5")
            for i, v in enumerate(vals):
                eixo.annotate(f"{v:.1f}", (i, v), ha="center", va="bottom", fontsize=9)
            eixo.set_title(tit)
            eixo.grid(axis="y", alpha=.3)
        fig.suptitle(f"Desempenho nos 4 cenários (média de {repeticoes} execuções)")
        fig.tight_layout()
        fig.savefig(os.path.join(pasta, "grafico_cenarios.png"), dpi=150)
        fig, ax = plt.subplots(figsize=(7, 4))
        for c, rtt in [(1, 25), (2, 100)]:
            ws = [1, 16, 64, 256]
            ax.plot(ws, [vz[(w, c)] for w in ws], "o-", label=f"RTT {rtt} ms")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xlabel("Janela (pacotes)")
        ax.set_ylabel("Vazão (Mbps)")
        ax.grid(alpha=.3, which="both")
        ax.legend()
        ax.set_title("Vazão x tamanho da janela")
        fig.tight_layout()
        fig.savefig(os.path.join(pasta, "grafico_janela.png"), dpi=150)
        fig, ax = plt.subplots(figsize=(6, 3.5))
        vals = [cdn["vazao_A"] or 0, cdn["vazao_B"] or 0, cdn["vazao_auto"] or 0]
        ax.bar(["Servidor A (perto)", "Servidor B (longe)", "Escolha automática"], vals,
               color=["#2ca02c", "#d62728", "#1f4e79"])
        for i, v in enumerate(vals):
            ax.annotate(f"{v:.1f}", (i, v), ha="center", va="bottom")
        ax.set_ylabel("Vazão (Mbps)")
        ax.set_title("Mini-CDN")
        fig.tight_layout()
        fig.savefig(os.path.join(pasta, "grafico_mini_cdn.png"), dpi=150)
        return True, "grafico_cenarios.png, grafico_janela.png, grafico_mini_cdn.png"
    except Exception as erro:
        return False, f"não gerados ({erro}); instale com: pip install matplotlib"


if args.so_graficos:
    titulo(f"Gráficos dos resultados em:\n {pasta}")
    passo("Gerar os gráficos",
          "lê resultados.csv, resultados_janela.csv e os números do mini-CDN da última pasta de resultados "
          "e desenha grafico_cenarios.png, grafico_janela.png e grafico_mini_cdn.png com o matplotlib.")
    ok, detalhe = gerar_graficos(pasta, ler_cdn(pasta))
    print(f"  [{'OK' if ok else 'FALHOU'}] {detalhe}")
    sys.exit(0 if ok else 1)

try:
    inicio_geral = time.time()
    # ================================================================ preparação
    titulo("Preparando arquivos de teste")
    passo("Criar os arquivos de teste",
          f"cria em codigo/arquivos os arquivos de {args.mb} MB, 1 MB e 2 MB (conteúdo fixo, igual nos dois PCs, "
          "para o SHA-256 bater) e um arquivo de 3 MB para testar o upload.")
    for nome, tamanho in [(ARQ, args.mb * 1_000_000), ("teste1MB.bin", 1_000_000), ("teste2MB.bin", 2_000_000)]:
        criar_arquivo(nome, tamanho)
    upload = os.path.join(pasta, "arquivo_para_upload.bin")
    with open(upload, "wb") as f:
        f.write(os.urandom(3_000_000))

    print("  arquivos prontos.")
    passo("Abrir os servidores locais",
          f"abre o servidor A na porta {PORTA_A} e o servidor B na porta {PORTA_B}. O B tem 60 ms de atraso "
          "extra para simular um servidor longe no teste do mini-CDN.")
    iniciar_servidor(PORTA_A)
    iniciar_servidor(PORTA_B, "--atraso", "60")

    if args.so_capturas:
        os.remove(upload)                     # não é usado neste modo
        titulo("Capturas para o Wireshark")
        if not DUMPCAP:
            sys.exit("Wireshark não encontrado. Instale pelo wireshark.org (marcando 'Install Npcap' e,\n"
                     "na tela do Npcap, 'Support loopback traffic') e rode de novo.")
        if not INTERFACE:
            sys.exit("O Wireshark está instalado, mas a interface de loopback não apareceu.\n"
                     "Reinstale o Npcap marcando 'Support loopback traffic'.")
        print(f"  usando {DUMPCAP}\n  interface: {INTERFACE}")
        passo("Captura: login, lista e erros",
              "grava os pacotes de um login com lista de arquivos, de uma senha errada e de um pedido "
              "de arquivo que não existe.")
        c1 = capturar("captura_login_lista_erros", 12, lambda: (cliente("cap_lista", "list"),
                                                               cliente("cap_senha", "--senha", "x", "list"),
                                                               cliente("cap_inexistente", "get", "naoexiste.bin")))
        passo("Captura: download com perda",
              "grava um download de 2 MB com RTT de 100 ms e 5% de perda: aparecem os DADOS, os ACKs "
              "e as retransmissões.")
        c2 = capturar("captura_download_rtt100_perda5", 15,
                      lambda: cliente("cap_download", "--rtt", "100", "--perda", "0.05", "get", "teste2MB.bin"))
        passo("Captura: escolha do servidor",
              "grava os PINGs e PONGs que o cliente usa para medir o RTT de cada servidor e escolher o menor.")
        c3 = capturar("captura_escolha_servidor", 12,
                      lambda: cliente("cap_cdn", "get", "teste1MB.bin", servidor=f"{SERV_B},{SERV_A}"))
        passo("Captura completa",
              "grava numa captura só todos os tipos de mensagem: lista, senha errada, erro, download "
              "com perda, upload e escolha de servidor. É a que abre no Wireshark.")
        pequeno = os.path.join(pasta, "upload_captura.bin")
        with open(pequeno, "wb") as f:
            f.write(os.urandom(500_000))

        def tudo():                                   # todos os tipos de mensagem numa captura só
            cliente("tudo_lista", "list")
            cliente("tudo_senha_errada", "--senha", "errada", "list")
            cliente("tudo_inexistente", "get", "naoexiste.bin")
            cliente("tudo_download_com_perda", "--rtt", "100", "--perda", "0.05", "get", "teste1MB.bin")
            cliente("tudo_upload", "put", pequeno)
            cliente("tudo_escolha_servidor", "get", "teste1MB.bin", servidor=f"{SERV_B},{SERV_A}")
        c4 = capturar("captura_completa", 30, tudo)
        os.remove(pequeno)
        try:
            os.remove(os.path.join("arquivos", "upload_captura.bin"))
        except OSError:
            pass
        ok = all([c1, c2, c3, c4])
        detalhe = "4 arquivos .pcapng em capturas/" if ok else \
            "não gravou: rode o .cmd como administrador (botão direito > Executar como administrador)"
        print(f"  [{'OK' if ok else 'FALHOU'}] Capturas do Wireshark: {detalhe}")
        caminho = os.path.join(pasta, "RESUMO_DOS_TESTES.md")
        texto = open(caminho, encoding="utf-8").read()
        texto = re.sub(r"^\| Capturas do Wireshark \|.*$",
                       f"| Capturas do Wireshark | {'✅ OK' if ok else '❌ FALHOU'} | {detalhe} |", texto, flags=re.M)
        open(caminho, "w", encoding="utf-8").write(texto)
        titulo(f"PRONTO. Capturas em:\n {CAPS}")
        if args.abrir_wireshark and c4:
            # instala o dissector (campos do cabeçalho com nome) na pasta de plugins do usuário
            lua = os.path.join(AQUI, "..", "capturas", "rc2_dissector.lua")
            plugins = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Wireshark", "plugins")
            try:
                os.makedirs(plugins, exist_ok=True)
                shutil.copy(lua, plugins)
                print(f"  dissector instalado em {plugins}")
            except OSError as erro:
                print(f"  não consegui instalar o dissector ({erro}); copie o rc2_dissector.lua manualmente")
            passo("Abrir o Wireshark",
                  "copia o rc2_dissector.lua para os plugins do Wireshark (mostra os campos do nosso "
                  "cabeçalho com nome) e abre a captura completa.")
            programa = next((p for p in [os.path.join(os.path.dirname(DUMPCAP), "Wireshark.exe"),
                                         shutil.which("wireshark") or ""] if p and os.path.exists(p)), None)
            if programa:
                print("  abrindo o Wireshark com a captura completa...")
                subprocess.Popen([programa, "-r", c4, "-Y", f"udp.port == {PORTA_A} || udp.port == {PORTA_B}"])
            else:
                print(f"  abra no Wireshark o arquivo: {c4}")
        sys.exit(0)

    if args.cdn_remoto:
        titulo(f"Verificando o servidor do outro computador ({args.cdn_remoto})")
        passo("Testar a conexão com o outro PC",
              "pede a lista de arquivos ao servidor B (o outro computador) para ver se o firewall deixa "
              "o UDP passar.")
        for tentativa in range(6):
            s = cliente("00_conexao_outro_pc", "list", servidor=args.cdn_remoto)
            if "Login feito" in s:
                print("  conexão OK")
                break
            print("  ainda sem resposta, tentando de novo...")
            time.sleep(5)
        else:
            sys.exit("\nO outro computador não respondeu na porta 5000 (UDP).\n"
                     "Provável firewall: no outro PC, em 'Windows Defender Firewall > Permitir um aplicativo',\n"
                     "marque o Python em 'Particular' e 'Público'. Depois rode os dois EXECUTAR.cmd de novo.")

    if not args.so_cdn_e_graficos:
        # ================================================================ 1) funcionalidades
        titulo("1) Testes de funcionamento (login, lista, download, upload, erros)")
        passo("Login e lista de arquivos", "o cliente faz login com usuário e senha e pede a lista de arquivos do servidor A.")
        s = cliente("01_lista", "list")
        marcar("Login e lista de arquivos", "Login feito" in s and ARQ in s, "lista recebida")
        passo("Senha errada", "tenta entrar com a senha 'errada'. O servidor tem que recusar.")
        s = cliente("02_senha_errada", "--senha", "errada", "list")
        marcar("Senha obrigatória", "senha incorreta" in s, "senha errada recusada")
        passo("Arquivo que não existe", "pede o download de naoexiste.bin. O cliente tem que mostrar uma mensagem de erro.")
        s = cliente("03_arquivo_inexistente", "get", "naoexiste.bin")
        marcar("Erro: arquivo inexistente", "não existe" in s, "mensagem de erro exibida")
        passo("Servidor desligado", "fala com a porta 5199, onde não há servidor. O cliente tem que avisar falha de comunicação depois das tentativas.")
        s = cliente("04_servidor_desligado", "list", servidor="127.0.0.1:5199")
        marcar("Erro: falha de comunicação", "falha de comunicação" in s, "servidor desligado detectado")
        passo("Download + SHA-256", "baixa teste2MB.bin com a janela deslizante e compara o SHA-256 do servidor com o do arquivo recebido.")
        s = cliente("05_download", "get", "teste2MB.bin")
        marcar("Download + SHA-256", "integridade      : OK" in s, "hashes iguais")
        passo("Upload + SHA-256", "envia um arquivo de 3 MB para o servidor, que confere o SHA-256 antes de salvar.")
        s = cliente("06_upload", "put", upload)
        for _ in range(20):                       # espera o servidor terminar de conferir e salvar
            time.sleep(0.5)
            log_a = open(os.path.join(LOGS, f"servidor_{PORTA_A}.txt"), encoding="utf-8").read()
            if "arquivo_para_upload.bin (integridade OK)" in log_a:
                break
        marcar("Upload + SHA-256", "arquivo_para_upload.bin (integridade OK)" in log_a, "servidor conferiu o hash")
        passo("Detecção de dados corrompidos", "estraga 2% dos pacotes no caminho. O checksum CRC32 do cabeçalho detecta, o pacote é descartado e reenviado.")
        s = cliente("07_corrupcao", "--corromper", "0.02", "get", "teste2MB.bin")
        corrompidos = valor(r"corrompidos\s+: (\d+)", s, int) or 0
        marcar("Detecção de dados corrompidos", corrompidos > 0 and "integridade      : OK" in s,
               f"{corrompidos} pacotes estragados descartados e reenviados")
        passo("Retransmissão e timeout", "baixa 2 MB com RTT de 100 ms e 5% de perda. Os pacotes perdidos estouram o timeout e são retransmitidos.")
        s = cliente("08_perda", "--rtt", "100", "--perda", "0.05", "get", "teste2MB.bin")
        retx = valor(r"retransmissões\s+: (\d+)", s, int) or 0
        marcar("Retransmissão e timeout (5% de perda)", retx > 0 and "integridade      : OK" in s,
               f"{retx} retransmissões, arquivo íntegro")
        try:
            os.remove(os.path.join("arquivos", "arquivo_para_upload.bin"))
        except OSError:
            pass

        # ================================================================ 2) capturas
        if args.sem_capturas:
            print("\n  (capturas do Wireshark ficam para o GRAFICOS_E_WIRESHARK.cmd)")
        else:
            titulo("2) Capturas para o Wireshark")
            passo("Gravar as capturas do Wireshark",
                  "usa o dumpcap (vem com o Wireshark) para gravar os pacotes de um login, de um download "
                  "com perda e da escolha de servidor em arquivos .pcapng.")
            if DUMPCAP and INTERFACE:
                c1 = capturar("captura_login_lista_erros", 12, lambda: (cliente("cap_lista", "list"),
                                                                       cliente("cap_senha", "--senha", "x", "list")))
                c2 = capturar("captura_download_rtt100_perda5", 15,
                              lambda: cliente("cap_download", "--rtt", "100", "--perda", "0.05", "get", "teste2MB.bin"))
                c3 = capturar("captura_escolha_servidor", 12,
                              lambda: cliente("cap_cdn", "get", "teste1MB.bin", servidor=f"{SERV_B},{SERV_A}"))
                ok = all([c1, c2, c3])
                marcar("Capturas do Wireshark", ok, "salvas em capturas/" if ok else
                       "não gravou (rode o PowerShell como administrador ou capture manualmente)")
            else:
                marcar("Capturas do Wireshark", False, "Wireshark/Npcap não encontrado: capture manualmente")

        # ================================================================ 3) desempenho
        cenarios = [(1, 25, 0.0), (2, 100, 0.0), (3, 100, 0.05), (4, 400, 0.05)]
        csv_cen = os.path.join(pasta, "resultados.csv")
        hashes = None
        for numero, rtt, perda in cenarios:
            for r in range(args.repeticoes):
                if r == 0:
                    titulo(f"3) Desempenho: cenário {numero} (RTT {rtt} ms, perda {perda:.0%})"
                           f"  [{(time.time() - inicio_geral) / 60:.0f} min]")
                passo(f"Cenário {numero}, repetição {r + 1} de {args.repeticoes}",
                      f"baixa o arquivo de {args.mb} MB com RTT de {rtt} ms e {perda:.0%} de perda simulados, "
                      "mede tempo, vazão, RTT e retransmissões e salva uma linha em resultados.csv.")
                s = cliente(f"cenario{numero}_rep{r + 1}", "--rtt", str(rtt), "--perda", str(perda),
                            "--cenario", str(numero), "--csv", csv_cen, "get", ARQ)
                if args.sem_detalhes:
                    print("  resumo: " + " | ".join(l.strip() for l in s.splitlines()
                                                    if l.startswith(("tempo", "vazão", "integridade"))))
                if hashes is None and "SHA-256 recebido" in s:
                    hashes = (re.search(r"SHA-256 original : (\w+)", s).group(1),
                              re.search(r"SHA-256 recebido : (\w+)", s).group(1))
        linhas = list(csv.DictReader(open(csv_cen, encoding="utf-8")))

        def media(c, coluna):
            v = [float(l[coluna]) for l in linhas if l["cenario"] == str(c)]
            return sum(v) / len(v) if v else 0

        todos_ok = all(l["integridade_ok"] == "True" for l in linhas)
        marcar(f"4 cenários com arquivo de {args.mb} MB", len(linhas) == 4 * args.repeticoes and todos_ok,
               f"{len(linhas)} execuções, integridade OK em todas" if todos_ok else "alguma execução falhou")

        # ================================================================ 4) janela
        titulo("4) Tamanho da janela (stop-and-wait x janela deslizante)")
        csv_jan = os.path.join(pasta, "resultados_janela.csv")
        for w in [1, 16, 64, 256]:
            passo(f"Janela de {w} pacote{'s' if w > 1 else ''}",
                  f"baixa 1 MB com janela {w} (" + ("1 = stop-and-wait: espera o ACK de cada pacote" if w == 1
                                                     else "vários pacotes no ar antes de esperar ACK") +
                  "), com RTT de 25 ms e depois de 100 ms.")
            for c, rtt in [(1, 25), (2, 100)]:
                s = cliente(f"janela{w}_cenario{c}", "--rtt", str(rtt), "--janela", str(w), "--cenario", str(c),
                            "--csv", csv_jan, "get", "teste1MB.bin")
                vazao = valor(r"vazão\s+: ([\d.]+)", s)
                print(f"  janela {w:>4}, RTT {rtt:>3} ms: {vazao} Mbps", flush=True)
        jan = list(csv.DictReader(open(csv_jan, encoding="utf-8")))
        vz = {(int(l["janela"]), int(l["cenario"])): float(l["vazao_mbps"]) for l in jan}
        marcar("Janela deslizante x stop-and-wait", vz[(256, 2)] > vz[(1, 2)],
               f"RTT 100 ms: {vz[(1, 2)]:.2f} Mbps (janela 1) x {vz[(256, 2)]:.2f} Mbps (janela 256)")

    else:
        # aproveita os resultados da última execução: refaz só o mini-CDN e os gráficos
        anterior = open(os.path.join(pasta, "RESUMO_DOS_TESTES.md"), encoding="utf-8").read()
        for req, ok, det in re.findall(r"^\| (.+?) \| (✅ OK|❌ FALHOU) \| (.*) \|$", anterior, re.M):
            if req not in ("Mini-CDN", "Gráficos"):
                checklist.append((req, ok.startswith("✅"), det))
        achou = re.search(r"SHA-256 original : (\w+)\nSHA-256 recebido : (\w+)", anterior)
        hashes = achou.groups() if achou else None

    cenarios = [(1, 25, 0.0), (2, 100, 0.0), (3, 100, 0.05), (4, 400, 0.05)]
    linhas = list(csv.DictReader(open(os.path.join(pasta, "resultados.csv"), encoding="utf-8")))

    def media(c, coluna):
        v = [float(l[coluna]) for l in linhas if l["cenario"] == str(c)]
        return sum(v) / len(v) if v else 0

    jan = list(csv.DictReader(open(os.path.join(pasta, "resultados_janela.csv"), encoding="utf-8")))
    vz = {(int(l["janela"]), int(l["cenario"])): float(l["vazao_mbps"]) for l in jan}

    # ================================================================ 5) mini-CDN
    titulo("5) Mini-CDN (o cliente escolhe o servidor de menor RTT)")
    if args.cdn_remoto:
        # servidor A = o outro computador (rede real); servidor B = este PC simulando estar longe (60 ms)
        perto, longe = args.cdn_remoto, SERV_B
    else:
        perto, longe = SERV_A, SERV_B
    passo("Baixar só do servidor A (perto)",
          f"baixa o arquivo de {args.mb} MB só do servidor {perto}" +
          (" (o OUTRO computador, pela rede de verdade)." if args.cdn_remoto else "."))
    s_a = cliente("cdn_so_servidor_A", "get", ARQ, servidor=perto)
    passo("Baixar só do servidor B (longe)",
          f"baixa o mesmo arquivo só do servidor {longe}, que tem 60 ms de atraso extra.")
    s_b = cliente("cdn_so_servidor_B", "get", ARQ, servidor=longe)
    passo("Escolha automática do servidor",
          "o cliente recebe os dois servidores, manda PING para cada um, mede o RTT e baixa do que "
          "responder mais rápido.")
    s_auto = cliente("cdn_escolha_automatica", "get", ARQ, servidor=f"{longe},{perto}")
    escolha = "\n".join(l for l in s_auto.splitlines() if l.startswith(("RTT para", "Servidor escolhido")))
    print(escolha)
    cdn = dict(vazao_A=valor(r"vazão\s+: ([\d.]+)", s_a), vazao_B=valor(r"vazão\s+: ([\d.]+)", s_b),
               vazao_auto=valor(r"vazão\s+: ([\d.]+)", s_auto), tempo_B=valor(r"tempo\s+: ([\d.]+)", s_b),
               tempo_auto=valor(r"tempo\s+: ([\d.]+)", s_auto))
    marcar("Mini-CDN", "Servidor escolhido" in s_auto and "integridade      : OK" in s_auto,
           escolha.splitlines()[-1] if escolha else "sem escolha")

    # ================================================================ 6) gráficos
    salvar_cdn(cdn)
    if args.sem_graficos:
        print("\n  (gráficos ficam para o GRAFICOS_E_WIRESHARK.cmd)")
    else:
        titulo("6) Gráficos")
        passo("Gerar os gráficos",
              "lê resultados.csv e resultados_janela.csv e desenha grafico_cenarios.png, grafico_janela.png "
              "e grafico_mini_cdn.png com o matplotlib.")
        ok, detalhe = gerar_graficos(pasta, cdn)
        marcar("Gráficos", ok, detalhe)

    # ================================================================ resumo
    passo("Escrever o resumo",
          "junta o checklist do enunciado, os hashes, as médias e o mini-CDN em RESUMO_DOS_TESTES.md.")
    minutos = (time.time() - inicio_geral) / 60
    R = resumo.append
    R("# Resumo dos testes\n")
    R(f"- Data: {datetime.datetime.now():%d/%m/%Y %H:%M} · duração: {minutos:.0f} min")
    R(f"- Computador: {platform.node()} · {platform.system()} {platform.release()} · "
      f"{platform.processor() or platform.machine()} · {os.cpu_count()} núcleos · Python {platform.python_version()}")
    R(f"- Arquivo de teste: {ARQ} · repetições por cenário: {args.repeticoes}\n")
    R("## Checklist do enunciado\n\n| Requisito | Resultado | Detalhe |\n|---|---|---|")
    for req, ok, det in checklist:
        R(f"| {req} | {'✅ OK' if ok else '❌ FALHOU'} | {det} |")
    R("\n## Integridade (SHA-256)\n")
    if hashes:
        R(f"```\nSHA-256 original : {hashes[0]}\nSHA-256 recebido : {hashes[1]}\n```")
    R("\n## Desempenho (média por cenário)\n\n| Cenário | RTT / perda | Tempo (s) | Vazão (Mbps) | "
      "RTT medido (ms) | Retransmissões | Perda medida (%) |\n|---|---|---|---|---|---|---|")
    for n, rtt, p in cenarios:
        R(f"| {n} | {rtt} ms / {p:.0%} | {media(n, 'tempo_s'):.1f} | {media(n, 'vazao_mbps'):.2f} | "
          f"{media(n, 'rtt_medido_ms'):.1f} | {media(n, 'retransmissoes'):.0f} | {media(n, 'perda_medida_pct'):.2f} |")
    R("\n## Tamanho da janela (arquivo de 1 MB, sem perda)\n\n| Janela | RTT 25 ms | RTT 100 ms |\n|---|---|---|")
    for w in [1, 16, 64, 256]:
        R(f"| {w} | {vz[(w, 1)]:.2f} Mbps | {vz[(w, 2)]:.2f} Mbps |")
    R("\n## Mini-CDN\n")
    if args.cdn_remoto:
        R(f"Servidor A = **outro computador** ({perto}, rede real) · Servidor B = este computador "
          f"({longe}) simulando um servidor longe (+60 ms)")
    else:
        R(f"Servidor A = {perto} · Servidor B = {longe} (mesmo computador, com 60 ms de atraso)")
    R(f"\n```\n{escolha}\n```\n")
    R(f"- Só servidor A: {cdn['vazao_A']} Mbps · só servidor B: {cdn['vazao_B']} Mbps "
      f"({cdn['tempo_B']} s) · escolha automática: {cdn['vazao_auto']} Mbps ({cdn['tempo_auto']} s)")
    R("\nA saída completa de cada comando está na pasta `logs`.")
    with open(os.path.join(pasta, "RESUMO_DOS_TESTES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(resumo) + "\n")
    os.remove(upload)

    if args.dois_pcs:
        avisar_fim(args.cdn_remoto.split(":")[0])
    titulo(f"PRONTO em {minutos:.0f} min. Resultados em:\n {pasta}")
    print("\n".join(f"  [{'OK' if ok else 'FALHOU'}] {req}" for req, ok, _ in checklist))
finally:
    for p in servidores:
        p.terminate()
