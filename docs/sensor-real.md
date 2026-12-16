# Ligar um sensor EMG de verdade (opcional)

> **Não é dispositivo médico.** Este kit é educativo. Não usar para diagnóstico, tratamento nem como meio de
> comunicação de quem depende dele. O kit não foi testado com nenhuma pessoa.

O kit roda inteiro com dados **simulados**. Esta página é para quem quer, por conta própria, trocar a simulação por
um sensor de músculo (EMG) caseiro e ver o mesmo caminho do sinal com o próprio corpo.

## ⚠️ Segurança primeiro (leia tudo antes de colar qualquer eletrodo)

1. **Só aparelho a bateria.** O circuito com eletrodo na pele nunca pode ter caminho até a rede elétrica (tomada).
   - Notebook **desligado da tomada** (só na bateria) enquanto os eletrodos estão na pele; **ou**
   - um **isolador USB** (isolamento galvânico) entre o Arduino e o computador.
   - Nada de fonte de parede, carregador ligado, monitor externo ou cabo de rede no mesmo computador nesse momento.
2. **Nunca** ligue eletrodo a algo que esteja na tomada. Uma falha na fonte pode levar corrente ao rosto.
3. Pele limpa e sem ferida; eletrodo descartável novo; pare se arder, coçar ou esquentar.
4. Não use em quem tem marca-passo ou outro implante eletrônico, nem em crianças.
5. Não é dispositivo médico. Quem perdeu a fala precisa de acompanhamento profissional (fonoaudiologia, médico).

## Peças (sem preço: varia com loja e data)

- 1 placa Arduino (Uno, Nano ou parecida) com cabo USB.
- Módulos de EMG de músculo para Arduino (1 por canal; para 4 canais, 4 módulos), do tipo que entrega uma saída
  analógica de 0 a 5 V.
- Eletrodos descartáveis de gel (adesivos) e os cabos com garra que vêm com o módulo.
- Baterias que o módulo pedir (muitos módulos usam bateria própria, o que já ajuda no isolamento).
- Opcional e recomendado: isolador USB.

## Como ligar

- Saída de cada módulo → entradas analógicas A0, A1, A2, A3 do Arduino. GND comum entre módulos e Arduino.
- Posições sugeridas no rosto (uma por canal): queixo/abaixo da boca, bochecha, logo abaixo da mandíbula (embaixo
  do queixo, perto da língua) e canto da boca. O eletrodo de referência vai num ponto ósseo (atrás da orelha).

## Programa do Arduino (manda 4 números por linha, ~1000 vezes por segundo)

```cpp
void setup() { Serial.begin(115200); }
void loop() {
  unsigned long t = micros();
  Serial.print(analogRead(A0)); Serial.print(',');
  Serial.print(analogRead(A1)); Serial.print(',');
  Serial.print(analogRead(A2)); Serial.print(',');
  Serial.println(analogRead(A3));
  while (micros() - t < 1000) {}   // ~1000 amostras/s
}
```

Na placa Uno, 115200 baud dá para ~1000 linhas/s curtas; se perder linhas, baixe a taxa e ajuste `TAXA` no código.

## Gravar, treinar e testar com o seu corpo

O adaptador fica em `voz_silenciosa/sensor_real.py` e precisa do `pyserial` (`pip install pyserial`).

```bash
# 1. grave cada frase umas 20 vezes (articule sem som, boca e língua como se falasse)
python3 -m voz_silenciosa.sensor_real gravar --porta /dev/ttyACM0 --frase "água" --vezes 20
python3 -m voz_silenciosa.sensor_real gravar --porta /dev/ttyACM0 --frase "sim" --vezes 20
# 2. treine só com as suas gravações (separa 25% para teste)
python3 -m voz_silenciosa.sensor_real treinar
# 3. teste ao vivo
python3 -m voz_silenciosa.sensor_real testar --porta /dev/ttyACM0
```

**Cada pessoa precisa gravar os próprios exemplos.** O modelo da simulação não serve para o seu músculo, e o modelo
treinado com o seu rosto não serve para outra pessoa. Eletrodo colado um pouco fora do lugar também muda o sinal:
grave de novo quando trocar os eletrodos.

## O que esperar

O acerto alto da simulação **não** vale para o sensor caseiro. Sinal real tem mais ruído, cansaço, suor e
deslocamento do eletrodo. Comece com 2 ou 3 frases bem diferentes e só depois aumente.
