# TP Redes de Computadores II (CSI510 · UFOP): transferência confiável de arquivos sobre UDP

Matheus Abelardo Trevenzole Araújo · Carlos Henrique Brambati Gomes Sobrinho

Protocolo próprio sobre UDP: cabeçalho com checksum, janela deslizante (Selective Repeat),
retransmissão por timeout, conferência por SHA-256 e mini-CDN (o cliente escolhe o servidor de menor RTT).

## Estrutura
| Pasta / arquivo | Conteúdo |
|---|---|
| `codigo/` | `protocolo.py`, `servidor.py`, `cliente.py`, `experimentos.py`, `testar_tudo.py` e o [README do código](codigo/README.md) |
| `relatorio/relatorio_completo.pdf` | relatório no modelo SBC |
| `resultados_meu_pc/2026-12-14_2056/` | resultados dos testes: [RESUMO_DOS_TESTES.md](resultados_meu_pc/2026-12-14_2056/RESUMO_DOS_TESTES.md), CSVs, gráficos e capturas `.pcapng` |
| `capturas/rc2_dissector.lua` | plugin do Wireshark que mostra os campos do cabeçalho |
| `EXECUTAR.cmd` | roda todos os testes passo a passo nos dois computadores |
| `EXECUTAR_SO_CDN_E_GRAFICOS.cmd` | refaz só o mini-CDN e os gráficos |
| `EXECUTAR_CAPTURAR_E_ABRIR_WIRESHARK.cmd` | grava as capturas e abre o Wireshark |

## Como rodar
Precisa de Python 3.11+ (os gráficos usam `matplotlib`).

- **Dois computadores na mesma rede:** dois cliques no `EXECUTAR.cmd` nos dois PCs. O primeiro aberto vira o
  servidor B; o segundo roda todos os testes e mostra na tela cada passo.
- **Um computador:** `cd codigo` e `python testar_tudo.py --repeticoes 1`
- **Na mão:** veja [codigo/README.md](codigo/README.md).

Os arquivos de teste (`.bin`) não estão no repositório: o `testar_tudo.py` cria eles sozinho em `codigo/arquivos/`.
