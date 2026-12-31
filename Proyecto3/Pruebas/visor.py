"""Pruebas sin hardware de los archivos de Octave y las tramas del ESP32."""
import sys
from pathlib import Path
import struct
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Visor"))
from osciloscopio import N, CAB, Receptor, demo, ventana


def bloque(n):
    b = CAB.pack(b'CE3!', n, 8500*n, 0, 2, 75, 0)
    b += struct.pack('<Hh', 1310, -97)*N
    return b + struct.pack('<H', sum(b) % 65536)


rx = Receptor()
mal = bytearray(bloque(1))
mal[20] ^= 4
flujo = b'boot\r\n' + bloque(0) + mal + bloque(2)
r = []
for i in range(0,len(flujo),23):
    r.extend(rx.extraer(flujo[i:i+23]))
assert [z[0] for z in r] == [0,2]
assert rx.invalidas == 1 and r[1][-1][-1] == (1310,-97)
for modo in range(3):
    y = demo(modo)
    assert len(y) >= 299 and len(ventana(y, 150)) == 150
print('Visor verificado con tramas incompletas, errores de suma y señales de Octave.')
