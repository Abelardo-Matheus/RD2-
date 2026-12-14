"""
experimentos.py - Roda os 4 cenários do enunciado e faz os gráficos.

  1) deixe o servidor rodando:  python servidor.py
  2) rode:                      python experimentos.py teste80MB.bin
  Resultado: resultados.csv e grafico_cenarios.png
  (para os gráficos: pip install matplotlib)
"""
import csv
import subprocess
import sys

arquivo = sys.argv[1] if len(sys.argv) > 1 else "teste80MB.bin"
repeticoes = int(sys.argv[2]) if len(sys.argv) > 2 else 3
cenarios = [(1, 25, 0.00), (2, 100, 0.00), (3, 100, 0.05), (4, 400, 0.05)]   # (nº, RTT ms, perda)

for numero, rtt, perda in cenarios:
    for r in range(repeticoes):
        print(f"\n=== Cenário {numero}: RTT {rtt} ms, perda {perda:.0%} (repetição {r + 1}) ===")
        subprocess.run([sys.executable, "cliente.py", "--rtt", str(rtt), "--perda", str(perda),
                        "--cenario", str(numero), "--csv", "resultados.csv", "get", arquivo])

# ---------------- gráficos (média de cada cenário) ----------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    sys.exit("Instale o matplotlib para gerar os gráficos: pip install matplotlib")

linhas = list(csv.DictReader(open("resultados.csv")))
def media(cenario, coluna):
    valores = [float(l[coluna]) for l in linhas if l["cenario"] == str(cenario)]
    return sum(valores) / len(valores) if valores else 0

nomes = [f"C{n}\n{rtt} ms / {perda:.0%}" for n, rtt, perda in cenarios]
metricas = [("vazao_mbps", "Vazão (Mbps)"), ("rtt_medido_ms", "RTT medido (ms)"),
            ("perda_medida_pct", "Perda medida (%)"), ("retransmissoes", "Retransmissões")]
fig, eixos = plt.subplots(2, 2, figsize=(10, 7))
for eixo, (coluna, titulo) in zip(eixos.flat, metricas):
    valores = [media(n, coluna) for n, _, _ in cenarios]
    eixo.bar(nomes, valores, color="#3b6ea5")
    for i, v in enumerate(valores):
        eixo.annotate(f"{v:.1f}", (i, v), ha="center", va="bottom", fontsize=9)
    eixo.set_title(titulo)
    eixo.grid(axis="y", alpha=0.3)
fig.suptitle("Desempenho nos 4 cenários (média das repetições)")
fig.tight_layout()
fig.savefig("grafico_cenarios.png", dpi=150)
print("\nGráfico salvo em grafico_cenarios.png")
