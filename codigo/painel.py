"""
painel.py - Dashboard web (funcionalidade extra).

Mostra AO VIVO, no navegador, os números de quem está ENVIANDO um arquivo:
RTT, vazão (throughput), perdas, retransmissões e a janela atual.

Como funciona (só biblioteca padrão do Python, nada para instalar):
  - o protocolo.py atualiza o dicionário 'painel_dados' a cada 0,25 s durante o envio;
  - este arquivo abre um servidor HTTP pequeno em http://127.0.0.1:8080 (ou 8081... se estiver ocupada)
    e abre o navegador sozinho:
      /       -> a página (HTML + JavaScript)
      /dados  -> os números atuais em JSON
  - a página pede /dados a cada meio segundo e redesenha os números e o gráfico.

Uso: python servidor.py --painel      (mostra os downloads que o servidor envia)
     python cliente.py --painel put x (mostra o upload que o cliente envia)
"""
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import protocolo

PORTA_PAINEL = 8080

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Painel - TP Redes II</title>
<style>
 body{font-family:Segoe UI,Arial,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:24px}
 h1{margin:0 0 4px;font-size:22px} .sub{color:#94a3b8;margin-bottom:18px}
 .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
 .card{background:#1e293b;border-radius:10px;padding:14px}
 .rot{color:#94a3b8;font-size:13px} .val{font-size:30px;font-weight:700;margin-top:4px}
 .peq{color:#94a3b8;font-size:12px;margin-top:2px}
 .barra{background:#334155;border-radius:6px;height:12px;margin-top:8px;overflow:hidden}
 .barra div{height:100%;background:#38bdf8;width:0}
 canvas{background:#1e293b;border-radius:10px;width:100%;height:260px;margin-top:14px}
 .leg span{display:inline-block;margin-right:16px;font-size:13px}
</style></head><body>
<h1>Painel ao vivo do protocolo</h1>
<div class="sub">Estado: <b id="estado">-</b> &middot; tempo <b id="tempo">0</b> s &middot;
 progresso <b id="prog">0</b>%</div>
<div class="barra" style="margin-bottom:18px"><div id="bprog"></div></div>
<div class="cards">
 <div class="card"><div class="rot">RTT medido</div><div class="val"><span id="rtt">-</span> ms</div>
  <div class="peq">timeout (RTO): <span id="rto">-</span> ms</div></div>
 <div class="card"><div class="rot">Vazão agora</div><div class="val"><span id="vaz">-</span> Mbps</div>
  <div class="peq">média: <span id="vazm">-</span> Mbps</div></div>
 <div class="card"><div class="rot">Perdas detectadas</div><div class="val" id="perdas">-</div>
  <div class="peq">pacotes que estouraram o timeout</div></div>
 <div class="card"><div class="rot">Retransmissões</div><div class="val" id="ret">-</div>
  <div class="peq"><span id="taxa">-</span>% de tudo que foi enviado</div></div>
 <div class="card"><div class="rot">Janela atual</div><div class="val"><span id="noar">-</span> / <span id="jan">-</span></div>
  <div class="peq">pacotes no ar sem ACK / janela máxima</div><div class="barra"><div id="bjan"></div></div></div>
</div>
<canvas id="graf" width="1100" height="260"></canvas>
<div class="leg"><span style="color:#38bdf8">&#9632; vazão (Mbps)</span><span style="color:#f59e0b">&#9632; RTT (ms)</span></div>
<script>
const $ = id => document.getElementById(id);
function linha(ctx, pts, idx, maxv, cor, w, h){
  if(pts.length < 2) return;
  const t0 = pts[0][0], t1 = pts[pts.length-1][0] || 1;
  ctx.strokeStyle = cor; ctx.lineWidth = 2; ctx.beginPath();
  pts.forEach((p, i) => {
    const x = 40 + (p[0]-t0) / Math.max(t1-t0, 0.001) * (w-50);
    const y = h-20 - p[idx] / maxv * (h-40);
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  });
  ctx.stroke();
}
function grafico(h){
  const c = $("graf"), ctx = c.getContext("2d"), W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#94a3b8"; ctx.font = "12px Segoe UI";
  if(!h || h.length < 2){ ctx.fillText("o gráfico aparece durante uma transferência", 40, H/2); return; }
  const mv = Math.max(1, ...h.map(p => p[1])) * 1.1, mr = Math.max(1, ...h.map(p => p[2])) * 1.1;
  ctx.fillText(mv.toFixed(0) + " Mbps", 4, 16); ctx.fillText(mr.toFixed(0) + " ms", W-60, 16);
  linha(ctx, h, 1, mv, "#38bdf8", W, H);
  linha(ctx, h, 2, mr, "#f59e0b", W, H);
}
async function atualizar(){
  try{
    const d = await (await fetch("/dados")).json();
    $("estado").textContent = d.estado;
    $("tempo").textContent = d.tempo_s ?? 0;
    $("prog").textContent = d.progresso ?? 0;
    $("bprog").style.width = (d.progresso ?? 0) + "%";
    $("rtt").textContent = d.rtt_ms ?? "-";       $("rto").textContent = d.rto_ms ?? "-";
    $("vaz").textContent = d.vazao_mbps ?? "-";   $("vazm").textContent = d.vazao_media_mbps ?? "-";
    $("perdas").textContent = d.perdas ?? "-";    $("ret").textContent = d.retransmissoes ?? "-";
    $("taxa").textContent = d.taxa_retransmissao ?? "-";
    $("noar").textContent = d.no_ar ?? "-";       $("jan").textContent = d.janela ?? "-";
    $("bjan").style.width = d.janela ? (100 * d.no_ar / d.janela) + "%" : "0";
    grafico(d.historico);
  }catch(e){ $("estado").textContent = "sem conexão com o programa"; }
}
setInterval(atualizar, 500); atualizar();
</script></body></html>"""


class Atendente(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/dados"):
            corpo, tipo = json.dumps(protocolo.painel_dados).encode(), "application/json"
        else:
            corpo, tipo = PAGINA.encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):          # não suja o terminal com cada pedido do navegador
        pass


def iniciar(porta=PORTA_PAINEL, abrir_navegador=True):
    """Abre o painel numa thread separada (o programa continua normalmente).
    Se a porta 8080 estiver ocupada por outro programa, tenta 8081, 8082... Abre o navegador sozinho."""
    for tentativa in range(porta, porta + 10):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", tentativa), Atendente)
            break
        except OSError:
            print(f"  (porta {tentativa} ocupada por outro programa, tentando a próxima)")
    else:
        print("Não consegui abrir o painel web: as portas 8080 a 8089 estão ocupadas.")
        return None
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    endereco = f"http://127.0.0.1:{tentativa}"
    print(f"Painel web aberto: {endereco}")
    if abrir_navegador:
        try:
            webbrowser.open(endereco)
        except Exception:
            pass
    return endereco
