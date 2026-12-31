"""Osciloscopio CE1112. Uso: python Visor/osciloscopio.py COM5 o --demo."""
import argparse
import csv
import struct
import time
from collections import deque
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

FS = 20_000_000 / 1333
N = 128
CAB = struct.Struct("<4sIIIBBH")
LARGO = CAB.size + 4*N + 2
MODOS = ("Suma", "Tono", "Multitono")
COLORES = ("#55d9ea", "#f7c45b", "#79e1a7")
ESCALAS = (2.0, 2.0, .5)
DATOS = Path(__file__).resolve().parents[1] / "Documentacion" / "datos"


class Receptor:
    """Resincroniza en la firma y valida la suma de cada trama antes de usarla."""
    def __init__(self):
        self.buf = bytearray()
        self.invalidas = 0

    def extraer(self, nuevos):
        self.buf.extend(nuevos)
        while len(self.buf) >= LARGO:
            i = self.buf.find(b"CE3!")
            if i < 0:
                del self.buf[:-3]
                break
            del self.buf[:i]
            if len(self.buf) < LARGO:
                break
            trama = self.buf[:LARGO]
            _, num, us, perdidas, modo, familia, alarmas = CAB.unpack_from(trama)
            if (modo > 2 or familia not in (50, 75) or
                    sum(trama[:-2]) % 65536 != int.from_bytes(trama[-2:], "little")):
                self.invalidas += 1
                del self.buf[0]
                continue
            del self.buf[:LARGO]
            muestras = list(struct.iter_unpack("<Hh", trama[CAB.size:-2]))
            yield num, us, perdidas, modo, familia, alarmas, muestras


def demo(modo):
    # Usa directamente las curvas exportadas por el modelo, nunca las presenta como mediciones.
    filas = (DATOS / f"B{modo}.dat").read_text(encoding="ascii").splitlines()
    return [(None, round(float(f.split()[1])*1000)) for f in filas]


def ventana(datos, cantidad):
    # Último cruce ascendente que deja una ventana completa después del disparo.
    fin = len(datos)-cantidad
    if fin <= 0:
        return datos
    ini = next((k for k in range(fin, 0, -1)
                if datos[k-1][1] < 0 <= datos[k][1]), fin)
    return datos[ini:ini+cantidad]


class Osciloscopio:
    def __init__(self, raiz, puerto):
        self.raiz, self.puerto = raiz, puerto
        self.rx = Receptor()
        self.muestras = deque(maxlen=1800)
        self.modo, self.familia, self.pausa = 0, 75, False
        self.numero = self.inicio = None
        self.fs = self.perdidas = self.saltos = self.alarmas = 0
        self.ultima = time.monotonic()
        self.traza = []
        raiz.title("CE1112  ·  Osciloscopio digital")
        raiz.geometry("960x560")
        raiz.minsize(740, 430)
        barra = ttk.Frame(raiz, padding=10)
        barra.pack(fill="x")
        for i, nombre in enumerate(MODOS):
            ttk.Button(barra, text=f"{i}  {nombre}", command=lambda n=i: self.elegir(str(n))).pack(side="left", padx=2)
        if puerto:
            for key, familia in (("7", 75), ("5", 50)):
                ttk.Button(barra, text=f"{familia} Hz", command=lambda k=key: self.elegir(k)).pack(side="left", padx=2)
        self.boton = ttk.Button(barra, text="Pausa", command=self.congelar)
        self.boton.pack(side="right", padx=2)
        ttk.Button(barra, text="Guardar CSV", command=self.guardar).pack(side="right", padx=2)
        self.ms = tk.StringVar(value="20")
        ttk.Label(barra, text="ms").pack(side="right")
        ttk.Combobox(barra, textvariable=self.ms, values=(5, 10, 20), width=4, state="readonly").pack(side="right", padx=3)
        self.g = tk.Canvas(raiz, bg="#0e1c2b", highlightthickness=0)
        self.g.pack(fill="both", expand=True)
        self.estado = ttk.Label(raiz, padding=10)
        self.estado.pack(fill="x")
        raiz.bind("<Key>", lambda e: self.elegir(e.char))
        raiz.bind("<space>", lambda e: self.congelar())
        if not puerto:
            self.muestras.extend(demo(0))
        raiz.after(30, self.actualizar)

    def congelar(self):
        self.pausa = not self.pausa
        self.boton.config(text="Continuar" if self.pausa else "Pausa")

    def elegir(self, tecla):
        if tecla not in ("0", "1", "2", "5", "7"):
            return
        if self.pausa:
            self.congelar()
        if self.puerto:
            self.puerto.write(tecla.encode("ascii"))
        elif tecla in "012":
            self.modo = int(tecla)
            self.muestras.clear()
            self.muestras.extend(demo(self.modo))

    def recibir(self):
        for num, us, perd, modo, familia, alarmas, muestras in self.rx.extraer(
                self.puerto.read(self.puerto.in_waiting)):
            self.ultima = time.monotonic()
            if self.numero is not None and num != (self.numero+1) % 2**32:
                self.saltos += 1
                self.muestras.clear()
                self.inicio = None
            self.numero, self.perdidas = num, perd
            if self.inicio is None:
                self.inicio = (num, us)
            dn = (num-self.inicio[0]) % 2**32
            dt = (us-self.inicio[1]) % 2**32
            if dt >= 500000:
                self.fs = dn*N*1e6/dt
                self.inicio = (num, us)
            if (self.modo, self.familia) != (modo, familia):
                self.muestras.clear()
                self.modo, self.familia = modo, familia
            self.alarmas |= alarmas
            self.muestras.extend(muestras)

    def actualizar(self):
        if self.puerto:
            try:
                self.recibir()
            except OSError as error:
                messagebox.showerror("Puerto serie", str(error))
                self.raiz.destroy()
                return
        if not self.pausa:
            self.traza = ventana(list(self.muestras), round(int(self.ms.get())*FS/1000))
            self.dibujar()
        self.raiz.after(30, self.actualizar)

    def dibujar(self):
        g, m = self.g, self.modo
        g.delete("all")
        ancho, alto = g.winfo_width()-100, g.winfo_height()-108
        if ancho < 30 or alto < 30:
            return
        color, vmax = COLORES[m], ESCALAS[m]
        x, y = 71, 66
        dur = int(self.ms.get())
        def rotulo(a, b, texto, tinta="#a8bbcc", ancla="center", tam=10):
            g.create_text(a, b, anchor=ancla, text=texto, fill=tinta, font=("Segoe UI", tam))
        fuente = f"{self.puerto.port}  ·  {self.familia} Hz" if self.puerto else "Simulación de Octave  ·  225 Hz"
        rotulo(x, 28, f"{MODOS[m]}   /   V respecto a 2,5 V", color, "w", 13)
        rotulo(x+ancho, 28, fuente, "#e2ecf5", "e", 12)
        for i in range(11):
            xx = x+ancho*i/10
            g.create_line(xx, y, xx, y+alto, fill="#294156")
            rotulo(xx, y+alto+20, f"{i*dur/10:g}")
        rotulo(x+ancho+8, y+alto+20, "ms", ancla="w")
        for j in range(9):
            yy = y+alto*j/8
            g.create_line(x, yy, x+ancho, yy, fill="#71859b" if j==4 else "#294156")
            rotulo(x-12, yy, f"{vmax*(1-j/4):.3g}", ancla="e")
        if len(self.traza) < 2 or (self.puerto and time.monotonic()-self.ultima > 1):
            self.estado.config(text="Esperando datos a 921600 bit/s. Comprueba el puerto y el firmware.")
            return
        vs = [v/1000 for _, v in self.traza]
        g.create_line(*[(x+i*ancho*1000/(FS*dur), y+alto/2*(1-max(-1,min(1,v/vmax))))
                         for i,v in enumerate(vs)], width=2, fill=color)
        s = f"{max(vs)-min(vs):.3f} Vpp"
        if self.puerto:
            pin = sum(p for p,_ in self.traza)/len(self.traza)
            s += (f"    GPIO34 medio {pin:.1f} mV    Fs {self.fs:.1f} Hz    Tics perdidos {self.perdidas}"
                  f"    Saltos {self.saltos}    Tramas inválidas {self.rx.invalidas}    Alarmas 0x{self.alarmas:X}")
        else:
            s += "    Datos simulados con la alternativa B. Usa 0, 1 y 2 para cambiar de señal."
        self.estado.config(text=s)

    def guardar(self):
        if not self.traza:
            return
        ruta = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if ruta:
            with open(ruta, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["tiempo_nominal_ms","gpio34_mV","salida_mV","modo","familia_Hz","origen"])
                for i,(pin,v) in enumerate(self.traza):
                    w.writerow([i*1000/FS,pin,v,self.modo,self.familia,"serie" if self.puerto else "Octave"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puerto", nargs="?", help="por ejemplo COM5")
    parser.add_argument("--demo", action="store_true", help="usar el modelo sin abrir un puerto")
    args = parser.parse_args()
    port = None
    if args.puerto and not args.demo:
        try:
            import serial
            port = serial.Serial(args.puerto, 921600, timeout=0, write_timeout=.2)
        except (ImportError, OSError) as exc:
            parser.error(str(exc))
    try:
        root = tk.Tk()
        app = Osciloscopio(root, port)
        root.mainloop()
    finally:
        if port:
            port.close()
