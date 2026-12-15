# Resumo dos testes

- Data: 14/12/2026 21:45 · duração: 2 min
- Computador: DESKTOP-C3VV4C5 · Windows 11 · Intel64 Family 6 Model 186 Stepping 2, GenuineIntel · 12 núcleos · Python 3.14.11
- Arquivo de teste: teste80MB.bin · repetições por cenário: 3

## Checklist do enunciado

| Requisito | Resultado | Detalhe |
|---|---|---|
| Login e lista de arquivos | ✅ OK | lista recebida |
| Senha obrigatória | ✅ OK | senha errada recusada |
| Erro: arquivo inexistente | ✅ OK | mensagem de erro exibida |
| Erro: falha de comunicação | ✅ OK | servidor desligado detectado |
| Download + SHA-256 | ✅ OK | hashes iguais |
| Upload + SHA-256 | ✅ OK | servidor conferiu o hash |
| Detecção de dados corrompidos | ✅ OK | 25 pacotes estragados descartados e reenviados |
| Retransmissão e timeout (5% de perda) | ✅ OK | 146 retransmissões, arquivo íntegro |
| Capturas do Wireshark | ✅ OK | 4 arquivos .pcapng em capturas/ |
| 4 cenários com arquivo de 80 MB | ✅ OK | 12 execuções, integridade OK em todas |
| Janela deslizante x stop-and-wait | ✅ OK | RTT 100 ms: 0.10 Mbps (janela 1) x 13.27 Mbps (janela 256) |
| Mini-CDN | ✅ OK | Servidor escolhido: 192.168.1.5:5000 (menor RTT) |
| Gráficos | ✅ OK | grafico_cenarios.png, grafico_janela.png, grafico_mini_cdn.png |

## Integridade (SHA-256)

```
SHA-256 original : 93561f7a5c8e98be756b7c44b7d7ff0365672fce36afedbb30d65735e27aba7f
SHA-256 recebido : 93561f7a5c8e98be756b7c44b7d7ff0365672fce36afedbb30d65735e27aba7f
```

## Desempenho (média por cenário)

| Cenário | RTT / perda | Tempo (s) | Vazão (Mbps) | RTT medido (ms) | Retransmissões | Perda medida (%) |
|---|---|---|---|---|---|---|
| 1 | 25 ms / 0% | 23.3 | 27.46 | 53.5 | 0 | 0.00 |
| 2 | 100 ms / 0% | 38.4 | 16.65 | 122.3 | 0 | 0.00 |
| 3 | 100 ms / 5% | 89.1 | 7.18 | 111.3 | 5529 | 4.98 |
| 4 | 400 ms / 5% | 315.7 | 2.03 | 456.2 | 5614 | 5.03 |

## Tamanho da janela (arquivo de 1 MB, sem perda)

| Janela | RTT 25 ms | RTT 100 ms |
|---|---|---|
| 1 | 0.36 Mbps | 0.10 Mbps |
| 16 | 5.23 Mbps | 1.61 Mbps |
| 64 | 15.04 Mbps | 5.08 Mbps |
| 256 | 26.46 Mbps | 13.27 Mbps |

## Mini-CDN

Servidor A = **outro computador** (192.168.1.5:5000, rede real) · Servidor B = este computador (127.0.0.1:5101) simulando um servidor longe (+60 ms)

```
RTT para 127.0.0.1:5101 = 62.37 ms
RTT para 192.168.1.5:5000 = 6.36 ms
Servidor escolhido: 192.168.1.5:5000 (menor RTT)
```

- Só servidor A: 40.97 Mbps · só servidor B: 18.69 Mbps (34.24 s) · escolha automática: 40.69 Mbps (15.73 s)

A saída completa de cada comando está na pasta `logs`.
