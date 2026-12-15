# TP Redes de Computadores II (CSI510): transferência confiável sobre UDP

Integrantes: Matheus Abelardo Trevenzole Araújo (19.02.8108, matheus.trevenzoli@aluno.ufop.edu.br) · Carlos Henrique Brambati Gomes Sobrinho (21.1.8025, carlos.brambati@aluno.ufop.edu.br)

## Requisitos
- Python 3.11 ou mais novo (Windows, Linux ou macOS). Não precisa instalar nenhuma biblioteca.
- Só para os gráficos: `pip install matplotlib`

## Arquivos
| Arquivo | O que faz |
|---|---|
| `protocolo.py` | cabeçalho, simulação de rede e janela deslizante (parte comum) |
| `servidor.py` | servidor: login, lista, download e upload |
| `cliente.py` | cliente: list, get, put, escolha de servidor por RTT e medições |
| `experimentos.py` | roda os 4 cenários e gera o gráfico |
| `testar_tudo.py` | roda **todos** os testes do enunciado sozinho e salva os resultados |

## Testar tudo automaticamente
- **Com dois computadores:** dê dois cliques no `EXECUTAR.cmd` (pasta de cima) nos dois PCs, conectados à mesma rede.
  O primeiro aberto vira o servidor B; o segundo roda todos os testes. Os resultados ficam em `resultados_meu_pc/`.
- **Com um computador só:** `python testar_tudo.py` (ou `python testar_tudo.py --repeticoes 1`, mais rápido).

## Preparação
Crie o arquivo de teste de 80 MB dentro da pasta `arquivos`:
```
python -c "import os;os.makedirs('arquivos',exist_ok=True);open('arquivos/teste80MB.bin','wb').write(os.urandom(80_000_000))"
```

## Como usar
```
python servidor.py                              # porta 5000, senha redes2
python cliente.py list                          # lista os arquivos
python cliente.py get teste80MB.bin             # download (salva em downloads/)
python cliente.py put meu_arquivo.pdf           # upload
python cliente.py --rtt 100 --perda 0.05 get teste80MB.bin     # simula rede ruim
python cliente.py --corromper 0.01 get teste80MB.bin           # simula pacotes estragados
python experimentos.py teste80MB.bin            # 4 cenários x 3 repetições + gráfico
```

## Mini-CDN (dois servidores)
```
# máquina 1 e máquina 2:
python servidor.py
# (opcional, para simular um servidor longe:  python servidor.py --atraso 60)
# cliente:
python cliente.py --servidores IP1:5000,IP2:5000 get teste80MB.bin
```
O cliente mede o RTT dos dois servidores e baixa do mais rápido.
No Windows, permita o Python no firewall (rede privada) quando ele pedir.

## Opções
Cliente: `--servidores` · `--senha` · `--janela N` (1 = stop-and-wait) · `--rtt MS` · `--perda P` ·
`--corromper P` · `--csv ARQUIVO`
Servidor: `--porta` · `--senha` · `--pasta` · `--atraso MS`
