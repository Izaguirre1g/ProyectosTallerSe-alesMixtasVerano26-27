# Proyecto 2 - Sistema TDM (DTMF)

CE 1112 Taller de Señales Mixtas, TEC.

## Qué hace el sistema

Un teclado de 9 botones (matriz de 3 × 3) en la parte analógica. Al presionar un botón se mezclan dos frecuencias DTMF (una de las columnas f0 a f2 con una de las filas f3 a f5). La mezcla se transmite por sonido. Un Arduino la recibe, detecta cuáles dos frecuencias llegaron y enciende el LED correspondiente en un arreglo de 3 × 3. Todo con baterías de 9 V, en una maqueta sin cables expuestos.

## Orden de trabajo

1. Diseño en papel y simulación de todos los bloques, junto con el documento de diseño.
2. Montaje físico, solo después de defender el Proyecto 1 (comparten TL084, protoboards, baterías y trimpots).
3. Maqueta, ensayo y defensa al final.

## Decisiones tomadas

### Restricción de materiales

Se usa solo lo que trae la lista de compra. Lo que no alcanza y hay que comprar:

- 7 a 10 diodos 1N4148, solo si se elige la opción A (la lista trae 25 y la opción A necesita unos 32; la opción B usa 20)
- 9 pulsadores
- una tercera batería de 9 V para el Arduino

### Frecuencias

| Línea | Frecuencia |
|---|---|
| f3 (fila 1) | 697 Hz |
| f4 (fila 2) | 770 Hz |
| f5 (fila 3) | 852 Hz |
| f0 (columna 1) | 1209 Hz |
| f1 (columna 2) | 1336 Hz |
| f2 (columna 3) | 1477 Hz |

La más alta es 1477 Hz, así que el muestreo debe ser mayor a 2954 Hz. El ADC del Arduino Uno (unos 9.6 kS/s por defecto) alcanza.

### Alimentación

- Dos baterías de 9 V en serie dan ±9 V para los op-amps. El punto medio es la tierra.
- El LM386 se alimenta solo con +9 V y GND (soporta máximo 12 V).
- El Arduino usa su propia batería de 9 V.
- Todo comparte la misma tierra.

### Generación de las 6 frecuencias (opción A)

Un oscilador de puente de Wien por frecuencia, con un op-amp de un TL084 cada uno. Cada uno es una senoidal de unos ±2 V. La frecuencia es f = 1 / (2π·R·C), con C = 10 nF de poliéster en todos.

| f (Hz) | R necesaria | R fija | Trimpot de 20 kΩ ajustado a |
|---|---|---|---|
| 697 | 22.8 kΩ | 10 kΩ | 12.8 kΩ |
| 770 | 20.7 kΩ | 10 kΩ | 10.7 kΩ |
| 852 | 18.7 kΩ | 10 kΩ | 8.7 kΩ |
| 1209 | 13.2 kΩ | 4.7 kΩ | 8.5 kΩ |
| 1336 | 11.9 kΩ | 4.7 kΩ | 7.2 kΩ |
| 1477 | 10.8 kΩ | 4.7 kΩ | 6.1 kΩ |

- R1 y R2 de cada oscilador son iguales: la R fija en serie con un trimpot de 20 kΩ. Son 12 trimpots, uno por cada R.
- Red de ganancia: Rg = 100 kΩ a tierra; en la realimentación, 47 kΩ + 47 kΩ en serie con 100 kΩ + 22 kΩ + 22 kΩ, y dos diodos 1N4148 antiparalelos en paralelo con la rama de 100 kΩ + 22 kΩ + 22 kΩ.
- La ganancia al arrancar es de unos 3.4. Los diodos la bajan a menos de 3 cuando la amplitud llega a ±1.5 a ±2 V, y así se estabiliza.
- Esta red de ganancia está calculada solo con resistencias de la lista y queda por confirmar en la simulación.

### Generación de las 6 frecuencias (opción B)

Alternativa para el documento, con la misma lista de piezas. En la lista no hay 555, así que la opción B es un oscilador de relajación (Schmitt trigger) por frecuencia, con un op-amp del TL084 cada uno. Genera una onda cuadrada de unos ±7.5 V.

```
salida --22k-- pin + --22k-- GND        (β = 0.5)
salida --R-- pin -
pin - --20 nF-- GND                     (2 x 10 nF de poliéster en paralelo)
R = resistencia fija + trimpot de 20 kΩ
```

La frecuencia es f = 1 / (2·R·C·ln 3), con C = 20 nF. No depende de qué tan cerca de los rieles satura el op-amp.

| f (Hz) | R necesaria | R fija | Trimpot de 20 kΩ ajustado a |
|---|---|---|---|
| 697 | 32.6 kΩ | 14.7 kΩ (10k + 4.7k) | 17.9 kΩ |
| 770 | 29.6 kΩ | 14.7 kΩ | 14.9 kΩ |
| 852 | 26.7 kΩ | 14.7 kΩ | 12.0 kΩ |
| 1209 | 18.8 kΩ | 10 kΩ | 8.8 kΩ |
| 1336 | 17.0 kΩ | 10 kΩ | 7.0 kΩ |
| 1477 | 15.4 kΩ | 10 kΩ | 5.4 kΩ |

- El sumador usa entradas de 47 kΩ (en vez de 10 kΩ) y Rf de 10 kΩ. Cada fundamental llega a unos 2 V pico y la suma de dos queda en unos 4 V pico, igual que en la opción A. El teclado, la salida y el receptor no cambian.
- La cuadrada trae armónicos impares, pero ninguno cae sobre las 6 frecuencias de detección. Los de 697, 770 y 852 Hz caen en 2091, 2310 y 2556 Hz, y los de 1209 Hz en 3627 Hz. El filtro anti-aliasing los atenúa.
- Piezas: sin diodos en los osciladores (el diseño completo usa 20 de los 25, así que no hay que comprar diodos), 6 trimpots de 20 kΩ, resistencias de 22 kΩ ×13, 47 kΩ ×6, 10 kΩ ×9 y 4.7 kΩ ×6, y 12 capacitores de 10 nF en los osciladores más 3 en el filtro (15 de los 16).

Comparación con la opción A:

| | A: Wien (senoidal) | B: Schmitt (cuadrada) |
|---|---|---|
| Señal | Senoidal limpia | Cuadrada con armónicos impares |
| Arranque y amplitud | Depende de la ganancia y de los diodos | Siempre arranca, amplitud fija |
| Trimpots | 12 | 6 |
| Diodos extra a comprar | 7 a 10 | 0 |
| Riesgo | Afinar la ganancia en simulación | Armónicos hacia el micrófono |

### Teclado y mezcla

- Cada pulsador lleva +V a dos diodos 1N4148: uno hacia la línea de control de su columna y otro hacia la de su fila.
- Cada línea de control tiene 100 kΩ hacia la alimentación negativa.
- Seis interruptores de los dos CD4066 pasan la salida de cada oscilador hacia el sumador. Al presionar un botón se encienden solo dos: una columna y una fila.
- Los CD4066 se alimentan con un diodo 1N4148 en serie en cada riel (unos ±8.4 V), para no pasar de su límite de 18 V.
- Sumador: un op-amp inversor del TL084, con seis entradas de 10 kΩ y Rf = 10 kΩ. La salida es unos ±4 V pico.
- Alternativa para el documento (opción B): pulsadores de dos polos conectando directo columna y fila al sumador, sin diodos ni CD4066.

### Etapa de salida (transmisión por sonido)

- Atenuador entre el sumador y el LM386: salida del sumador, 1 MΩ, un nodo, y 22 kΩ a tierra. La entrada del LM386 queda en unos 0.06 V pico.
- LM386 con ganancia 20 (pines 1 y 8 sin conectar), alimentado con +9 V y GND. Entrada por el pin 3 con 1 µF de poliéster desde el nodo del atenuador; pin 2 a tierra.
- En el pin 6, 0.1 µF y 10 µF a tierra; pin 7 con 10 µF a tierra.
- Salida (pin 5) con 220 µF (positivo hacia el pin 5) a la bocina de 8 Ω, y la bocina a tierra.
- Sobre la bocina quedan unos 1.2 V pico (unos 0.09 W). La bocina aguanta 0.25 W, o sea unos 2 V pico, así que no subir más.
- Para más volumen, cambiar el 22 kΩ por 47 kΩ y no pasar de ahí.
- No lleva red de Zobel (no hay las piezas). Se agrega solo si en el montaje hay zumbido u oscilación.
- El micrófono debe quedar a pocos centímetros de la bocina.

### Receptor

- Microcontrolador: Arduino Uno.
- Una sola señal entra al ADC (el micrófono), así que el muestreo por defecto da unos 9.6 kS/s y el límite de Nyquist queda en 4.8 kHz. Sobra frente a los 2954 Hz que pide la frecuencia más alta.
- Micrófono: módulo HR0004 de la lista, alimentado con los 5 V del Arduino. La salida AO pasa por un capacitor de 1 µF de poliéster hacia la etapa de ganancia.
- Ganancia ajustable con un op-amp del TL084 (no inversor, ±9 V): entrada al pin +, con 100 kΩ a tierra en ese pin para fijar el nivel DC; el pin - lleva 4.7 kΩ a tierra; el potenciómetro B100K va entre la salida y el pin -. Ganancia de 1 a unas 22.
- Filtro anti-aliasing: Sallen-Key pasabajos de 2.º orden, ganancia 1, con otro op-amp del TL084. Dos resistencias de 4.7 kΩ en serie hacia el pin +; entre su unión y la salida, 20 nF (dos de 10 nF en paralelo); del pin + a tierra, 10 nF. Corte de unos 2.4 kHz, respuesta Butterworth. A 1477 Hz atenúa menos de 1 dB y a 4.8 kHz unos 12 dB.
- Entrada del ADC: la salida del filtro pasa por 1 µF de poliéster a un nodo; el nodo lleva 10 kΩ a los 5 V del Arduino y 10 kΩ a tierra, que lo centran en 2.5 V. Zener de 5.1 V del nodo a tierra (cátodo al nodo) como protección. Del nodo, 1 kΩ hacia A0.
- Se gastan 3 capacitores de 10 nF del filtro, que sumados a los 12 de los osciladores dan 15 de los 16 que hay.
- Riesgo: no se sabe si la salida AO del HR0004 es una señal analógica real o solo un nivel digital. Hay que revisarlo con el osciloscopio al montar; si no sirve, esta entrada se rediseña.

### Firmware del receptor

- Código en `proyecto2/receptor/receptor.ino`. Es un borrador que falta probar con señales sintéticas.
- Detección con Goertzel, una frecuencia por filtro (las 6 de la tabla), con ventana de 205 muestras a 8 kHz (25.6 ms). Con esa ventana, las frecuencias más cercanas (697 y 770 Hz) quedan separadas por unas 2 divisiones del análisis.
- Se muestrea con `micros()` cada 125 µs; `analogRead` tarda unos 112 µs. Antes de calcular se resta la media de la ventana para quitar el offset de 2.5 V.
- Se elige la mejor columna (f0 a f2) y la mejor fila (f3 a f5). Solo se enciende un LED si ambas superan un umbral de energía y le ganan 4 veces a la segunda de su grupo.
- El umbral `TH` es provisional y se calibra con la amplitud real que llegue al ADC.
- LED del 3 × 3 en los pines 2 a 10 (índice = fila × 3 + columna), cada uno con 220 Ω a tierra (unos 9 mA). El micrófono entra por A0.
- Prueba con señales sintéticas en `proyecto2/simulacion/prueba_deteccion.py` (Python con numpy y scipy). Repite la lógica del Arduino y prueba los 9 botones con 3 fases cada uno, para las dos opciones: A con senoidales y B con cuadradas que pasan por el filtro anti-aliasing. Resultado: 27 de 27 aciertos en las dos. Una sola frecuencia o solo ruido no enciende nada.
- Con `TH = 1e6` detecta hasta unas 20 cuentas del ADC por tono (unos 0.1 V pico en A0) y falla con 10. Con la ganancia del micrófono hay que garantizar al menos esa amplitud.
- Los 205 enteros de la ventana ocupan unos 410 bytes de los 2 KB del Uno. Captura y cálculo van en serie, así que el LED se actualiza unas 20 veces por segundo.

## Pendiente por definir

- Reparto del trabajo en el grupo.
- Elegir entre la opción A y la B después de simular (para el documento se presentan las dos).
- Calibrar el umbral con la amplitud real que llegue al ADC.
- Simulación de todos los bloques (la prueba del firmware con señales sintéticas ya está hecha).
