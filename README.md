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
| `EXECUTAR.cmd` | **o único arquivo para rodar:** menu com os testes do enunciado, capturas do Wireshark e os 3 extras |

## Como rodar
Precisa de Python 3.11+ (os gráficos usam `matplotlib`).

Dois cliques no **`EXECUTAR.cmd`** abre este menu:

| Opção | O que faz |
|---|---|
| 1 | **Tudo:** testes do enunciado nos dois PCs e, no fim, os 3 extras |
| 2 | só os testes do enunciado (abrir nos dois PCs; o primeiro aberto vira o servidor B) |
| 3 | só refazer o mini-CDN e os gráficos (abrir nos dois PCs) |
| 4 | só gravar as capturas e abrir o Wireshark |
| 5 | extra: painel web (http://localhost:8080) |
| 6 | extra: conexão rápida inspirada no QUIC |
| 7 | extra: criptografia ponta a ponta inspirada no QUIC |
| 8 | os 3 extras em sequência |

- **Um computador só (sem o menu):** `cd codigo` e `python testar_tudo.py --repeticoes 1`
- **Na mão:** veja [codigo/README.md](codigo/README.md).

Os arquivos de teste (`.bin`) não estão no repositório: o `testar_tudo.py` cria eles sozinho em `codigo/arquivos/`.
