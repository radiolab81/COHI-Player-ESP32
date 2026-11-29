"""Test der DAC-Bit-Formate (8, 8-in-16, 10, 12, 14, 16): Skalierung, Ausrichtung, Offset, Rundung, Ueberlauf.
Aufruf im Projektstamm:  gcc -O3 -o test/host_dsp test/host_dsp.c main/sdr_dsp.c -lm && python3 test/test_dacbits.py"""
import subprocess, os, sys
import numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

FS, N, FC, HOLD = 250e3, 16, 1000e3, 4            # HQ-Pfad, 4 MS/s
def tone_iq(n=1 << 15, amp=0.45):
    t = np.arange(n) / FS
    z = amp * (0.6 * np.exp(2j * np.pi * 20e3 * t) + 0.4 * np.exp(-2j * np.pi * 55e3 * t))
    iq = np.empty(2 * n, np.int16); iq[0::2] = np.round(z.real * 32767); iq[1::2] = np.round(z.imag * 32767)
    return iq

def run(iq, bits, dacbits, offset, gain=0.5, fc=FC):
    args = ['./test/host_dsp', str(bits), str(HOLD), str(fc), str(FS * N), '0', str(gain), '0', str(dacbits), str(1 if offset else 0)]
    r = subprocess.run(args, input=iq.tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8 if bits == 8 else np.uint16).astype(np.int64)

def signed(u, bits):                               # Zweierkomplement der Busbreite
    top = 1 << bits
    return np.where(u >= top // 2, u - top, u)

fails = 0
def check(ok, what):
    global fails
    print(("ok  " if ok else "FEHLER ") + what)
    if not ok: fails += 1

iq = tone_iq()
skip = 4096                                        # Einschwingen
y16 = signed(run(iq, 16, 16, False), 16)[skip:]
print("Referenz 16 Bit: max|y| = %d" % np.abs(y16).max())

for nb in (8, 10, 12, 14):
    yn_u = run(iq, 16, nb, False)[skip:]                         # 16-Bit-Wort, N gueltige Bits
    yn = signed(yn_u, 16)
    lim = (1 << (nb - 1)) - 1
    scale = 1 << (16 - nb)
    # 1) Skalierung relativ zu 16 Bit, Rundung (kein Abschneiden): Fehler <= 1 LSB, Mittelwert ~ 0
    err = yn.astype(float) * scale - y16
    check(np.abs(yn - np.round(y16 / scale)).max() <= 1, "N=%2d: y_N == y_16 / %d (+-1 LSB)" % (nb, scale))
    check(abs(err.mean()) < 0.05 * scale, "N=%2d: Rundung statt Abschneiden (mittlerer Fehler %.3f LSB_N)" % (nb, err.mean() / scale))
    # 2) Bereich und Ausrichtung: Zweierkomplement unten buendig (Bits N..15 = Vorzeichen)
    check(yn.max() <= lim and yn.min() >= -lim, "N=%2d: Bereich +-%d (gemessen %d..%d)" % (nb, lim, yn.min(), yn.max()))
    upper = yn_u >> (nb - 1)
    check(np.all((upper == 0) | (upper == (0xFFFF >> (nb - 1)))), "N=%2d: Bits %d..15 = Vorzeichenerweiterung" % (nb, nb))
    expect = 0.45 * 0.5 * (1 << (nb - 1))             # Peak der Eingangshuelle (0.45) * Gain (0.5) * 2^(N-1)
    check(abs(yn.max() - expect) < 0.12 * expect, "N=%2d: Aussteuerung stimmt (Peak %d, erwartet ca. %.0f)" % (nb, yn.max(), expect))
    # 3) Offset: exakt +2^(N-1), Bereich 1 .. 2^N-1
    yo = run(iq, 16, nb, True)[skip:]
    check(np.array_equal(yo, yn + (1 << (nb - 1))), "N=%2d: offset = y + 2^%d exakt" % (nb, nb - 1))
    check(yo.min() >= 1 and yo.max() <= (1 << nb) - 1, "N=%2d: Offset-Bereich 1..%d" % (nb, (1 << nb) - 1))

# 8 Bit nativ (uint8) == 8-in-16 (int16) -- gleiche Rechnung, anderes Speicherformat
y8n = signed(run(iq, 8, 8, False), 8)[skip:]
y816 = signed(run(iq, 16, 8, False), 16)[skip:]
check(np.array_equal(y8n, y816), "8 Bit nativ (uint8) == 8-in-16 (int16) Wert fuer Wert")
y8o = run(iq, 8, 8, True)[skip:]
check(np.array_equal(y8o, y8n + 128), "8 Bit nativ: offset = +128")

# 16 Bit unveraendert gegenueber Offset-Referenz
y16o = run(iq, 16, 16, True)[skip:]
check(np.array_equal(y16o, y16 + 32768), "N=16: offset = +32768 (wie bisher)")

# 4) Ueberlauf bei voller Uebersteuerung (beide Kanaele, Gain 4): nie ueber +-(2^(N-1)-1), kein Vorzeichenkipp.
#    Traeger 1013 kHz bei 4 MS/s: die Phase laeuft ueber alle Winkel (bei 1000 kHz waeren es nur 4 Werte)
over = np.empty(2 * 8192, np.int16); over[:] = 32767
for nb in (8, 10, 12, 14, 16):
    y = signed(run(over, 16, nb, False, gain=4.0, fc=1013e3), 16)[512:]
    lim = (1 << (nb - 1)) - 1
    check(y.max() <= lim and y.min() >= -lim and y.max() > 0.95 * lim, "N=%2d: Uebersteuerung begrenzt auf +-%d (gemessen %d..%d, Worst-Case erreicht)" % (nb, lim, y.min(), y.max()))

print("\nalle Tests bestanden" if not fails else "\n%d FEHLER" % fails)
sys.exit(1 if fails else 0)
