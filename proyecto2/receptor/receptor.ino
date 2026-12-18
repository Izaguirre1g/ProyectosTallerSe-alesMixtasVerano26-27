// Proyecto 2 - Receptor DTMF (Arduino Uno)
// Lee el microfono en A0, detecta las 2 frecuencias con Goertzel y
// enciende el LED del arreglo 3x3. Borrador: falta probarlo con senales sinteticas.

const int   N  = 205;                      // muestras por ventana
const float FS = 8000.0;                   // Hz (una muestra cada 125 us)
const float F[6] = {1209, 1336, 1477,      // f0..f2 columnas
                     697,  770,  852};     // f3..f5 filas
const uint8_t LED[9] = {2, 3, 4, 5, 6, 7, 8, 9, 10};  // indice = fila*3 + columna
const float TH = 1e6;                      // umbral de energia (se calibra)

int16_t x[N];
float coef[6];

void setup() {
  for (int k = 0; k < 6; k++) coef[k] = 2 * cos(2 * PI * F[k] / FS);
  for (int i = 0; i < 9; i++) pinMode(LED[i], OUTPUT);
}

float goertzel(int k) {
  float s1 = 0, s2 = 0;
  for (int i = 0; i < N; i++) {
    float s = x[i] + coef[k] * s1 - s2;
    s2 = s1;
    s1 = s;
  }
  return s1 * s1 + s2 * s2 - coef[k] * s1 * s2;
}

// Indice del mayor de p[a..a+2]; ok = supera TH y le gana 4x al segundo
int ganador(float *p, int a, bool &ok) {
  int m = a;
  for (int k = a + 1; k < a + 3; k++) if (p[k] > p[m]) m = k;
  float seg = 0;
  for (int k = a; k < a + 3; k++) if (k != m && p[k] > seg) seg = p[k];
  ok = (p[m] > TH) && (p[m] > 4 * seg);
  return m - a;
}

void loop() {
  long suma = 0;
  unsigned long t = micros();
  for (int i = 0; i < N; i++) {
    while (micros() - t < 125);            // muestreo a 8 kHz
    t += 125;
    x[i] = analogRead(A0);
    suma += x[i];
  }
  int media = suma / N;                    // quita el offset de 2.5 V
  for (int i = 0; i < N; i++) x[i] -= media;

  float p[6];
  for (int k = 0; k < 6; k++) p[k] = goertzel(k);

  bool okC, okR;
  int c = ganador(p, 0, okC);              // columna (f0..f2)
  int r = ganador(p, 3, okR);              // fila (f3..f5)

  for (int i = 0; i < 9; i++) digitalWrite(LED[i], LOW);
  if (okC && okR) digitalWrite(LED[r * 3 + c], HIGH);
}
