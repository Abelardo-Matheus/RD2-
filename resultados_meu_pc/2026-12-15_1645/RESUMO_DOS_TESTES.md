# Resumo dos testes

- Data: 15/12/2026 16:52 · duração: 7 min
- Computador: DESKTOP-C3VV4C5 · Windows 11 · Intel64 Family 6 Model 186 Stepping 2, GenuineIntel · 12 núcleos · Python 3.14.11
- Arquivo de teste: teste20MB.bin · repetições por cenário: 1

## Checklist do enunciado

| Requisito | Resultado | Detalhe |
|---|---|---|
| Login e lista de arquivos | ✅ OK | lista recebida |
| Senha obrigatória | ✅ OK | senha errada recusada |
| Erro: arquivo inexistente | ✅ OK | mensagem de erro exibida |
| Erro: falha de comunicação | ✅ OK | servidor desligado detectado |
| Download + SHA-256 | ✅ OK | hashes iguais |
| Upload + SHA-256 | ✅ OK | servidor conferiu o hash |
| Detecção de dados corrompidos | ✅ OK | 36 pacotes estragados descartados e reenviados |
| Retransmissão e timeout (5% de perda) | ✅ OK | 153 retransmissões, arquivo íntegro |
| 4 cenários com arquivo de 20 MB | ✅ OK | 4 execuções, integridade OK em todas |
| Janela deslizante x stop-and-wait | ✅ OK | RTT 100 ms: 0.10 Mbps (janela 1) x 18.47 Mbps (janela 256) |
| Mini-CDN | ✅ OK | Servidor escolhido: 127.0.0.1:5100 (menor RTT) |

## Integridade (SHA-256)

```
SHA-256 original : 2df68bc8c465e53cf915f8c18544c3ccb74f7a3d0f418a5e0a1434b9e28fc287
SHA-256 recebido : 2df68bc8c465e53cf915f8c18544c3ccb74f7a3d0f418a5e0a1434b9e28fc287
```

## Desempenho (média por cenário)

| Cenário | RTT / perda | Tempo (s) | Vazão (Mbps) | RTT medido (ms) | Retransmissões | Perda medida (%) |
|---|---|---|---|---|---|---|
| 1 | 25 ms / 0% | 1.9 | 85.21 | 30.3 | 0 | 0.00 |
| 2 | 100 ms / 0% | 6.4 | 25.02 | 107.2 | 0 | 0.00 |
| 3 | 100 ms / 5% | 20.6 | 7.75 | 101.6 | 1337 | 4.89 |
| 4 | 400 ms / 5% | 77.8 | 2.06 | 406.1 | 1343 | 4.86 |

## Tamanho da janela (arquivo de 1 MB, sem perda)

| Janela | RTT 25 ms | RTT 100 ms |
|---|---|---|
| 1 | 0.36 Mbps | 0.10 Mbps |
| 16 | 5.59 Mbps | 1.60 Mbps |
| 64 | 19.60 Mbps | 5.70 Mbps |
| 256 | 53.58 Mbps | 18.47 Mbps |

## Mini-CDN

Servidor A = 127.0.0.1:5100 · Servidor B = 127.0.0.1:5101 (mesmo computador, com 60 ms de atraso)

```
RTT para 127.0.0.1:5101 = 60.89 ms
RTT para 127.0.0.1:5100 = 0.33 ms
Servidor escolhido: 127.0.0.1:5100 (menor RTT)
```

- Só servidor A: 182.46 Mbps · só servidor B: 36.43 Mbps (4.39 s) · escolha automática: 185.37 Mbps (0.86 s)

A saída completa de cada comando está na pasta `logs`.
