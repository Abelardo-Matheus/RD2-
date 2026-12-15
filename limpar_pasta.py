"""
limpar_pasta.py - deixa a pasta TP_RC2_final só com o necessário para a entrega.
Tudo que for removido vai para a LIXEIRA (dá para recuperar).
Rodado pelo LIMPAR_PASTA.cmd.
"""
import os
import shutil
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(AQUI)

REMOVER = [
    "arquivos",                                   # cópia solta do arquivo de 80 MB
    "resultados",                                 # números antigos (ambiente de testes)
    "capturas/captura_download_rtt100_perda5.pcap",
    "capturas/captura_download_rtt100_perda5_decodificada.txt",
    "capturas/captura_escolha_servidor.pcap",
    "capturas/captura_escolha_servidor_decodificada.txt",
    "capturas/captura_login_lista_erros.pcap",
    "capturas/captura_login_lista_erros_decodificada.txt",
    "capturas/log_download_capturado.txt",
    "EXECUTAR_SO_CAPTURAS.cmd",                   # substituído pelo EXECUTAR_CAPTURAR_E_ABRIR_WIRESHARK
    "TP_RC2_relatorio_overleaf.zip",              # já está no Overleaf
    "codigo.rar",                                 # substituído pelo codigo.zip novo
    "codigo/Transferência_de_Arquivos_sobre_UDP_.pdf",   # versão antiga do relatório
    "codigo/__pycache__",
    "codigo/downloads",
    "relatorio/relatorio_simples.pdf",            # versão de estudo (continua no Overleaf)
    "relatorio/relatorio_simples.tex",
    "../TP_RC2",                                  # pasta antiga, com a primeira versão do código
]

CODIGO_ZIP = ["protocolo.py", "servidor.py", "cliente.py", "experimentos.py", "testar_tudo.py", "README.md"]


def para_lixeira(caminho):
    caminho = os.path.abspath(caminho)
    if os.name != "nt":
        shutil.rmtree(caminho) if os.path.isdir(caminho) else os.remove(caminho)
        return True
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT),
                    ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                    ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]

    op = SHFILEOPSTRUCTW()
    op.wFunc = 3                                   # FO_DELETE
    op.pFrom = caminho + "\0"                      # lista terminada em dois zeros
    op.fFlags = 0x40 | 0x10 | 0x04 | 0x400         # lixeira, sem perguntar, silencioso, sem erro na tela
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0


existentes = [p for p in REMOVER if os.path.exists(p)]
print("=" * 66)
print(" Limpeza da pasta TP_RC2_final (os itens vão para a LIXEIRA)")
print("=" * 66)
if not existentes:
    print("Nada para remover: a pasta já está limpa.")
else:
    print("Vou mover para a lixeira:")
    for p in existentes:
        print("   -", os.path.normpath(p))
    if input("\nConfirma? (S/N): ").strip().lower() not in ("s", "sim"):
        sys.exit("Cancelado. Nada foi apagado.")
    for p in existentes:
        print(("   ok      " if para_lixeira(p) else "   FALHOU  ") + os.path.normpath(p))

# zip do código para o Moodle (só o que foi pedido)
with zipfile.ZipFile("codigo.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for nome in CODIGO_ZIP:
        z.write(os.path.join("codigo", nome), nome)
    z.write(os.path.join("capturas", "rc2_dissector.lua"), "rc2_dissector.lua")
print("\nCriado codigo.zip (código + README + dissector do Wireshark) para enviar no Moodle.")

print("\nComo a pasta ficou:")
for raiz, pastas, arquivos in os.walk("."):
    pastas[:] = sorted(p for p in pastas if p not in (".git",))
    nivel = raiz.count(os.sep)
    if nivel > 2:
        continue
    print("   " + "   " * nivel + (os.path.basename(raiz) + "/" if raiz != "." else "TP_RC2_final/"))
    if nivel < 2:
        for a in sorted(arquivos):
            if a not in ("limpar_pasta.py", "LIMPAR_PASTA.cmd"):
                print("   " + "   " * (nivel + 1) + a)
para_lixeira(os.path.abspath(__file__))           # este script também vai para a lixeira
