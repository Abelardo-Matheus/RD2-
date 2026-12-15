# TP Redes de Computadores II (CSI510 · UFOP): transferência confiável de arquivos sobre UDP

Matheus Abelardo Trevenzole Araújo · Carlos Henrique Brambati Gomes Sobrinho

Protocolo próprio sobre UDP: cabeçalho com checksum, janela deslizante (Selective Repeat),
retransmissão por timeout, conferência por SHA-256 e mini-CDN (o cliente escolhe o servidor de menor RTT).

## Estrutura
| Pasta / arquivo | Conteúdo |
|---|---|
| `codigo/` | `protocolo.py`, `servidor.py`, `cliente.py`, `experimentos.py`, `testar_tudo.py`, `painel.py`, `cripto.py` e o [README do código](codigo/README.md) |
| `relatorio_completo.pdf` | relatório no modelo SBC (o `.tex` e as figuras estão em `relatorio/`) |
| `resultados_meu_pc/2026-12-14_2056/` | resultados dos testes: [RESUMO_DOS_TESTES.md](resultados_meu_pc/2026-12-14_2056/RESUMO_DOS_TESTES.md), CSVs, gráficos e capturas `.pcapng` |
| `capturas/rc2_dissector.lua` | plugin do Wireshark que mostra os campos do cabeçalho |
| `EXECUTAR.cmd` | **os testes:** menu com os testes do enunciado e os 3 extras, explicando cada passo |
| `EXECUTAR_UM_PC.cmd` | tudo em **um computador só** (os dois servidores no mesmo PC): testes rápidos, completos ou só os extras |
| `GRAFICOS_E_WIRESHARK.cmd` | gera os gráficos dos últimos resultados e grava as capturas / abre o Wireshark |

## Como rodar
Precisa de Python 3.11+ (os gráficos usam `matplotlib`).

Dois cliques no **`EXECUTAR.cmd`** abre este menu (cada passo mostra o que faz, o comando e a saída):

| Opção | O que faz |
|---|---|
| 1 | testes do enunciado nos dois PCs e, no fim, os 3 extras |
| 2 | só os testes do enunciado (abrir nos dois PCs; o primeiro aberto vira o servidor B) |
| 3 | só os 3 extras: painel web, conexão rápida e criptografia (1 PC, uns 2 minutos) |

Sem o segundo computador (ou numa rede que bloqueia a comunicação entre eles), use o **`EXECUTAR_UM_PC.cmd`**:
[1] testes rápidos (20 MB, 1 repetição) + extras, [2] testes completos (80 MB, 3 repetições), [3] só os extras.

Depois, dois cliques no **`GRAFICOS_E_WIRESHARK.cmd`**: [1] gera os gráficos da última pasta de resultados,
[2] grava as capturas e abre o Wireshark, [3] os dois.

- **Um computador só (sem o menu):** `cd codigo` e `python testar_tudo.py --repeticoes 1`
- **Na mão:** veja [codigo/README.md](codigo/README.md).

Os arquivos de teste (`.bin`) não estão no repositório: o `testar_tudo.py` cria eles sozinho em `codigo/arquivos/`.
