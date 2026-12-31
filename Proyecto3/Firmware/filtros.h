#pragma once

#include <stdint.h>
#include <limits.h>

namespace p3 {
constexpr uint32_t RELOJ = 20000000, PERIODO = 1333;
constexpr int D = 100;
constexpr int32_t UNO = 65536;
constexpr int ADC_1V = 664, ADC_4V = 1919;  // mV en GPIO34. Calibrar en el banco.

// Redondeo simétrico, empates alejándose de cero. Los divisores son positivos.
inline int64_t redondear(int64_t n, int32_t d) {
  return n >= 0 ? (n + d / 2) / d : -((-n + d / 2) / d);
}

inline int32_t limitar(int64_t n, bool& alarma) {
  if (n > INT32_MAX) { alarma = true; return INT32_MAX; }
  if (n < INT32_MIN) { alarma = true; return INT32_MIN; }
  return int32_t(n);
}

inline int32_t entrada(int mv) {
  static_assert(ADC_4V > ADC_1V, "Revisar puntos de calibracion");
  // mV referidos al canal 0..5 V, con centro en 2500 mV.
  return int32_t(redondear(int64_t(mv - ADC_1V) * 3000, ADC_4V - ADC_1V)) - 1500;
}

struct Biquad {
  int32_t b0, b1, b2, a1, a2;
  int32_t x1 = 0, x2 = 0, y1 = 0, y2 = 0;

  int32_t paso(int32_t x, bool& alarma) {
    const int64_t s = int64_t(b0)*x + int64_t(b1)*x1 + int64_t(b2)*x2
                    - int64_t(a1)*y1 - int64_t(a2)*y2;
    const int32_t y = limitar(redondear(s, UNO), alarma);
    x2 = x1; x1 = x;
    y2 = y1; y1 = y;
    return y;
  }
};

struct Salidas {
  int32_t suma, tono, armonicos;  // mV con signo, sin el centro de 2.5 V
  bool alarma;

  int32_t elegir(int modo) const {
    return modo == 1 ? tono : (modo == 2 ? armonicos : suma);
  }

  uint8_t dac(int modo, bool& recorte) const {
    const int escala = modo == 1 ? 1750 : (modo == 2 ? 500 : 2000);
    const int codigo = 128 + int(redondear(int64_t(120)*elegir(modo), escala));
    recorte = codigo < 0 || codigo > 255;
    return uint8_t(codigo < 0 ? 0 : (codigo > 255 ? 255 : codigo));
  }
};

struct Filtros {
  Biquad pa{65053, -130106, 65053, -130102, 64573};
  Biquad pb{4419, 8837, 4419, -74920, 27059};
  int32_t memoria[2*D]{};
  int i = 0, inicio = 3001;  // 200 ms para llenar el peine y estabilizar los IIR

  Salidas paso(int mv, bool familia50 = false) {
    const int32_t x = entrada(mv);
    bool alarma = false;
    const int32_t xq = limitar(int64_t(x)*UNO, alarma);
    const int32_t u = pb.paso(pa.paso(xq, alarma), alarma);
    const int32_t d = memoria[(i+D) % (2*D)], dd = memoria[i];
    memoria[i] = u;
    i = (i+1) % (2*D);

    // El peine y su complemento suman u[n-D] antes del redondeo a mV.
    const int64_t extremos = int64_t(u) + dd;
    const int32_t h = limitar(familia50
      ? redondear(extremos + d, 3)
      : redondear(extremos + 2LL*d, 4), alarma);
    const int32_t t = limitar(int64_t(d) - h, alarma);
    if (inicio > 0) {
      --inicio;
      return {x, 0, 0, alarma};
    }
    return {x, int32_t(redondear(t, UNO)), int32_t(redondear(h, UNO)), alarma};
  }
};
}  // namespace p3
