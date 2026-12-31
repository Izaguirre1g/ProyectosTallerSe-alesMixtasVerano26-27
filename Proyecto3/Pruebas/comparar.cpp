// Prueba de escritorio. Las columnas esperadas provienen de Octave.
#include "../Firmware/filtros.h"
#include <cstdio>
#include <fstream>

bool probar(const char* nombre, bool f50) {
  p3::Filtros filtro;
  std::ifstream f(nombre);
  int pin, v[3], d[3], n = 0;
  while (f >> pin >> v[0] >> v[1] >> v[2] >> d[0] >> d[1] >> d[2]) {
    const p3::Salidas y = filtro.paso(pin, f50);
    for (int i = 0; i < 3; ++i) {
      bool recorte;
      const int dac = y.dac(i, recorte);
      if (y.alarma || recorte || v[i] != y.elegir(i) || d[i] != dac) {
        std::fprintf(stderr, "%s: discrepancia en muestra %d, modo %d\n", nombre,n,i);
        return false;
      }
    }
    ++n;
  }
  std::printf("%s: %d muestras por modo\n", nombre, n);
  return f.eof() && n == 6752;
}

int main() {
  if (p3::entrada(664) != -1500 || p3::entrada(1919) != 1500) return 1;
  bool alarma = false;
  if (p3::limitar(INT64_C(3000000000), alarma) != INT32_MAX || !alarma) return 1;
  if (p3::redondear(-3,2) != -2 || p3::redondear(3,2) != 2) return 1;
  return !(probar("build/p75.txt", false) && probar("build/p50.txt", true));
}
