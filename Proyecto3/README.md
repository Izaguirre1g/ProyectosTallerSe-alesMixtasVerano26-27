# Proyecto 3 · Osciloscopio y filtrado digital

CE1112 · Verano 2026–2027 · Instituto Tecnológico de Costa Rica

- [Documento de diseño en PDF](Documentacion/DocumentacionTASM_P3.pdf) y [fuente LaTeX](Documentacion/DocumentacionTASM_P3.tex)
- [Guía de montaje para el laboratorio](Circuito/Guia_montaje.pdf) y [circuito para LTspice](Circuito/entrada.cir)
- [Modelo de Octave](Simulacion/simular.m) y [período del multitono para generador arbitrario](Circuito/multitono.csv)
- [Programa del ESP32](Firmware/Firmware.ino), [filtros Q15.16](Firmware/filtros.h) y [visor](Visor/osciloscopio.py)

El montaje usa el **ESP32 clásico** y los componentes indicados en la guía de montaje. Generador de dos canales, PC con USB, osciloscopio y multímetro son instrumentos del laboratorio. Las dos baterías de 9 V alimentan al TL084. El DAC integrado de GPIO25 deja libre el MCP4725. No se necesita comprar piezas.

## Antes de conectar el ADC

**GPIO34 solo recibe TP2. Nunca unir GPIO34 a TP1 ni a una fuente de 5 V.** S1 permite aislar la entrada durante el encendido. El divisor no protege contra una avería ni contra la pérdida del offset de CH1.

1. Seguir la guía impresa con U1 entre E24–E30 y F24–F30. Comprobar los rieles y el contacto de S1 con el circuito apagado. Usar alambre sólido de 22 AWG cortado a medida.
2. Unir todas las tierras al punto medio de las dos baterías. Dejar S1 abierto y GPIO34 sin conectar. Alimentar el ESP32 por USB, luego el TL084 con ±9 V. Ajustar el pin 1 a 1 V. Con CH1 en 3 V de continua y CH2 en 0 V, ajustar P1 hasta leer 2,500 V en TP1.
3. Configurar ambos canales para alta impedancia. En CH1 elegir multitono de 150, 300, 450, 600 y 750 Hz en fase, **500 mVpp en conjunto** y 3 V de continua. El CSV contiene 1024 muestras normalizadas de un solo período, una por fila, sin cabecera ni muestra final duplicada. Si el equipo acepta ese formato, repetirlo a 150 Hz (153,6 kmuestras/s). Ajustar amplitud y offset en el generador.
4. En CH2 seleccionar seno de 225 Hz sin continua. El ensayo principal usa 1 V pico (2 Vpp). También se simuló 1 Vpp. Comprobar los valores con el osciloscopio.
5. Con GPIO34 todavía libre, cerrar S1 y verificar TP1 y TP2 durante varios ciclos. Si salen de los márgenes indicados, abrir S1 y revisar el montaje. Abrir S1 y apagar antes de unir TP2 con GPIO34. Al reiniciar, confirmar la alimentación y las entradas antes de cerrar S1. Abrirlo antes de cambiar el offset, apagar el generador o retirar USB.

| Punto | Ubicación | Referencia nominal para 225 Hz y 2 Vpp en CH2 |
| --- | --- | --- |
| TP1 | Pin 8 del TL084 | 0,957–4,048 V. Debe permanecer entre 0 y 5 V |
| TP2 | F50, entrada adaptada | 0,647–1,939 V. Rango de trabajo de 0,15 a 2,45 V |
| TP3 | GPIO25 | DAC real de 8 bits, antes del RC. Centro ideal de 1,66 V |
| TP4 | H18 | Señal reconstruida por el seguidor y RC de 1 kΩ y 100 nF |

## Ver las señales

Ejecutar los comandos desde esta carpeta. La demostración usa las curvas de Octave y solo requiere Python 3 con Tk.

```powershell
python Visor/osciloscopio.py --demo
```

Para usar la placa, abrir `Firmware/Firmware.ino` en Arduino IDE. Seleccionar **ESP32 Dev Module** del paquete Espressif 3.x y cargar al ESP32 clásico. Cerrar el monitor serie. Instalar `pyserial` si hace falta con `python -m pip install pyserial`. Para localizar el puerto y abrirlo, sustituir COM5 por el que corresponda.

```powershell
python -m serial.tools.list_ports
python Visor/osciloscopio.py COM5
```

| Tecla | Resultado en el visor y en el DAC |
| --- | --- |
| 0 | Suma centrada. Escala del DAC de 2000 mV por 120 códigos |
| 1 | Senoide aislada. Escala de 1750 mV por 120 códigos |
| 2 | Multitono. Escala de 500 mV por 120 códigos |
| 7 | Familia principal, múltiplos impares de 75 Hz. Usar 225 Hz |
| 5 | Familia de múltiplos impares de 50 Hz. Usar 250 Hz |

Las teclas 5 y 7 cambian la familia en la placa. El generador se configura por separado. En modo de demostración solo hay datos de la familia principal. El visor muestra voltios referidos al canal sin la continua de 2,5 V. La salida del DAC tiene su propia escala y polarización. Para estimar el valor del visor en mV a partir de TP3, calcular `(255 × V_TP3 / 3,3 − 128) × escala / 120`.

Usar la media de GPIO34 que muestra el visor para la calibración de dos puntos descrita en el informe. La frecuencia indicada es una estimación entre tramas. Los errores de adquisición, saturación, DAC y temporización activan los bits 1, 2, 4 y 8 del campo de alarmas. Reiniciar la prueba tras corregir las causas. Los saltos de tramas indican saltos de secuencia en el puerto serie. Los tics perdidos corresponden a notificaciones de muestreo acumuladas.

## Reproducir los cálculos y compilar

1. Abrir `Simulacion` en GNU Octave con el paquete `signal` y ejecutar `simular`. El cálculo genera las tablas, curvas, el CSV y los vectores de prueba. Los datos para LaTeX ya se incluyen.
2. Abrir `Circuito/entrada.cir` en LTspice y ejecutar el análisis transitorio. Trazar `V(suma)`, `V(canalA)`, `V(canal)` y `V(pin)`. En el registro de SPICE se encuentran los extremos. La fuente de prueba de la salida RC es independiente del firmware. El modelo del operacional es aproximado.
3. Para regenerar el PDF, ejecutar dos veces `pdflatex DocumentacionTASM_P3.tex` desde `Documentacion`. Mantener la subcarpeta `datos` junto al archivo TeX.
4. Tras ejecutar Octave, verificar el código y el receptor desde `Proyecto3`. La prueba de escritorio presupone la calibración nominal del código original.

```powershell
g++ -std=c++17 -O2 Pruebas/comparar.cpp -o build/comparar.exe
.\build\comparar.exe
python Pruebas/visor.py
arduino-cli compile --fqbn esp32:esp32:esp32 Firmware
```

Se comprobaron las simulaciones con Octave 11.3 y LTspice 24.1.10, el firmware con Arduino-ESP32 3.3.12 y los tres modos contra 6752 muestras por familia. La compilación y la simulación dejan pendientes la carga, la calibración y la validación física. Conviene conservar capturas de TP1 a TP4 y un CSV de cada modo durante el ensayo.
