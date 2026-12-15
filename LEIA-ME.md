# TP Redes de Computadores II (CSI510)
Matheus Abelardo Trevenzole Araújo · Carlos Henrique Brambati Gomes Sobrinho

## Entrega no Moodle
- `codigo.zip`: código-fonte + README
- `relatorio/relatorio_completo.pdf`: relatório no modelo SBC

## O que tem na pasta
| Pasta / arquivo | Conteúdo |
|---|---|
| `codigo/` | `protocolo.py`, `servidor.py`, `cliente.py`, `experimentos.py`, `testar_tudo.py` e `README.md` |
| `relatorio/` | relatório completo (`.pdf` e `.tex`), modelo SBC e figuras |
| `resultados_meu_pc/` | resultados dos testes: `RESUMO_DOS_TESTES.md`, CSVs, gráficos, logs e capturas `.pcapng` |
| `capturas/rc2_dissector.lua` | faz o Wireshark mostrar o cabeçalho do protocolo |
| `EXECUTAR.cmd` | roda todos os testes nos dois computadores |
| `EXECUTAR_SO_CDN_E_GRAFICOS.cmd` | refaz só o mini-CDN e os gráficos |
| `EXECUTAR_CAPTURAR_E_ABRIR_WIRESHARK.cmd` | grava as capturas e abre o Wireshark |

## Demonstração rápida (pasta `codigo`)
```
python servidor.py
python cliente.py list
python cliente.py get teste80MB.bin
python cliente.py --rtt 100 --perda 0.05 get teste2MB.bin
```
O arquivo de teste é criado pelo comando do `codigo/README.md` (ou pelo `EXECUTAR.cmd`).
