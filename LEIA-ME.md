# TP Redes II: versão final simplificada

## Como testar tudo (automático)
1. Conecte os **dois computadores na mesma rede** (o Wi-Fi do celular funciona bem).
2. Dê dois cliques em **`EXECUTAR.cmd`** no primeiro PC. Ele fica esperando.
3. Dê dois cliques em **`EXECUTAR.cmd`** no segundo PC. Os dois se encontram e o segundo roda todos os testes (~30 min).
4. Se o Windows perguntar sobre o firewall, clique em **Permitir** (nos dois PCs).
5. Os resultados ficam no segundo PC, em `resultados_meu_pc\<data>\RESUMO_DOS_TESTES.md`, com os gráficos, os logs
   e as capturas do Wireshark (se o Wireshark estiver instalado).

Se os PCs não se acharem sozinhos, rode no segundo: `EXECUTAR.cmd IP_DO_PRIMEIRO` (o IP aparece na tela do primeiro).

| Pasta | O que tem |
|---|---|
| `codigo/` | Os 4 arquivos do programa e o README. **Isto vai para o Moodle.** |
| `relatorio/` | `relatorio_completo.pdf` (modelo SBC, para entregar) e `relatorio_simples.pdf` (para entender e estudar). Também tem os `.tex` editáveis. |
| `resultados/` | Números brutos dos testes (CSV), gráficos e logs |
| `capturas/` | Capturas para abrir no Wireshark e o `rc2_dissector.lua` |

## Falta só isto
1. Trocar `[Nome do Integrante 2]` e `[Nome do Integrante 3]` e os e-mails nos dois `.tex` e no `codigo/README.md`.
   Depois recompilar: envie a pasta `relatorio/` para o Overleaf (New Project → Upload Project).
2. Rodar o `EXECUTAR.cmd` nos dois PCs (mini-CDN em máquinas diferentes, como pede o enunciado).
3. Tirar 2 ou 3 prints do Wireshark abrindo os arquivos `.pcapng` gerados (ou os de `capturas/`).

## Para a apresentação
Leia o `relatorio_simples.pdf`: cada seção mostra o que o professor pediu e como foi feito.
