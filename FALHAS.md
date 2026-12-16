# FALHAS

| data | o que quebrou | menor correção | prompt \| infra |
|---|---|---|---|
| 16/12/2026 | painel não subia: porta 8765 (e 8790) já ocupada por outro serviço da máquina (`Address already in use`) | porta padrão 8731 + `--porta` para trocar | infra |
| 16/12/2026 | treino num só nível de ruído: acerto 100% em 0,2 e 37% em 0,5 (modelo decorou o ruído) | treinar com ruído sorteado de 0 a 0,8 por exemplo | prompt |
| 16/12/2026 | captura headless: canvas vazio (relógio do rAF ≠ performance.now em tempo virtual) e barra de confiança sem altura (padding do `.res div`) | desenhar com performance.now; `.res .barra{padding:0}` | infra |
