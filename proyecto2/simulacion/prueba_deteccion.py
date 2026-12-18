"""Proyecto 2 - prueba de la deteccion DTMF con senales sinteticas.

Repite la logica de receptor.ino (Goertzel, 205 muestras a 8 kHz, resta de media,
umbral TH y regla de 4x) y la prueba con las 9 combinaciones de botones.

Dos tipos de senal, una por cada opcion de generacion:
  A: dos senoidales (osciladores de Wien)
  B: dos cuadradas (osciladores Schmitt) que pasan por el filtro anti-aliasing
     (Sallen-Key de 2.o orden, corte de 2.4 kHz) antes de muestrearse.

Uso:  python3 prueba_deteccion.py
"""
import numpy as np
from scipy import signal

FS = 8000.0          # muestreo del ADC
N = 205              # muestras por ventana
TH = 1e6             # umbral de energia (igual que receptor.ino)
F = np.array([1209, 1336, 1477, 697, 770, 852], dtype=float)  # f0..f2 col, f3..f5 fila
FINO = 192000.0      # frecuencia "analogica" para simular el filtro
FC_AAF = 2394.0      # corte del anti-aliasing
AMP = 100.0          # amplitud de cada tono en cuentas del ADC (unos 0.5 V pico)
RUIDO = 5.0          # ruido en cuentas (RMS)
rng = np.random.default_rng(1)


def goertzel(x, f):
    coef = 2 * np.cos(2 * np.pi * f / FS)
    s1 = s2 = 0.0
    for v in x:
        s = v + coef * s1 - s2
        s2, s1 = s1, s
    return s1 * s1 + s2 * s2 - coef * s1 * s2


def ganador(p):
    m = int(np.argmax(p))
    seg = max(p[k] for k in range(3) if k != m)
    return m, (p[m] > TH) and (p[m] > 4 * seg)


def detectar(x):
    x = np.round(x).astype(int)
    x = x - int(x.sum() // N)
    p = np.array([goertzel(x, f) for f in F])
    c, okc = ganador(p[0:3])
    r, okr = ganador(p[3:6])
    return (r, c) if (okc and okr) else None


def senal(tipo, fc, fr, fase=0.0):
    """N muestras a 8 kHz que ve el ADC (con offset de 512 y ruido)."""
    t = np.arange(int(N * FINO / FS) + 4000) / FINO
    if tipo == "A":
        v = AMP * (np.sin(2 * np.pi * fc * t + fase) + np.sin(2 * np.pi * fr * t))
    else:  # B: cuadradas, fundamental de AMP cuentas
        a = AMP * np.pi / 4
        v = a * (np.sign(np.sin(2 * np.pi * fc * t + fase)) + np.sign(np.sin(2 * np.pi * fr * t)))
    b, a_ = signal.butter(2, FC_AAF, fs=FINO)
    v = signal.lfilter(b, a_, v)[4000:]          # quita el transitorio del filtro
    idx = (np.arange(N) * FINO / FS).astype(int)
    return 512 + v[idx] + rng.normal(0, RUIDO, N)


if __name__ == "__main__":
    for tipo in ("A", "B"):
        bien = 0
        pot_min = 1e30
        for r in range(3):
            for c in range(3):
                for fase in (0.0, 1.3, 2.7):
                    x = senal(tipo, F[c], F[3 + r], fase)
                    bien += detectar(x) == (r, c)
        total = 27
        print(f"Opcion {tipo}: {bien}/{total} detecciones correctas")

    # una sola frecuencia y solo ruido no deben encender nada
    x = 512 + AMP * np.sin(2 * np.pi * 1336 * np.arange(N) / FS) + rng.normal(0, RUIDO, N)
    print("Solo una frecuencia ->", detectar(x))
    x = 512 + rng.normal(0, RUIDO, N)
    print("Solo ruido ->", detectar(x))

    # amplitud minima que detecta (opcion A, boton fila 2, columna 2)
    for amp in (40, 20, 10, 5, 2):
        x = 512 + amp * (np.sin(2 * np.pi * 1336 * np.arange(N) / FS)
                         + np.sin(2 * np.pi * 770 * np.arange(N) / FS))
        x += rng.normal(0, RUIDO, N)
        print(f"Amplitud {amp:>3} cuentas por tono ->", detectar(x))
