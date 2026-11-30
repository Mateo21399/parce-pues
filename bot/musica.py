"""Música decembrina ORIGINAL hecha por el programa. La componemos aquí mismo, así que no tiene
derechos de autor de nadie y Instagram no la silencia.

Estilos:
  cumbia    acordeón, guacharaca y cascabeles
  chucu     guitarra eléctrica y órgano, estilo chucu-chucu de los 70
  papayera  trompetas, bombo y platillos, como banda de pueblo
  marimba   marimba y campanitas sobre ritmo tropical
"""
import wave

import numpy as np

SR = 44100
BPM = {"cumbia": 100, "chucu": 112, "papayera": 118, "marimba": 104}
ESTILOS = list(BPM)

ACORDES = ["G", "D", "G", "D", "C", "G", "D", "G"]
NOTAS_ACORDE = {"G": [55, 59, 62], "D": [54, 57, 62], "C": [55, 60, 64]}
BAJO = {"G": (43, 50), "D": (38, 45), "C": (48, 43)}

# Melodías: por compás, (inicio en corcheas, duración en corcheas, nota MIDI)
M_PARRANDA = [
    [(0, 1, 74), (1, 1, 71), (2, 1, 74), (3, 2, 79), (5, 1, 78), (6, 2, 76)],
    [(0, 1, 74), (1, 1, 72), (2, 1, 71), (3, 1, 69), (4, 3, 78), (7, 1, 74)],
    [(0, 2, 71), (2, 1, 74), (3, 2, 79), (5, 1, 79), (6, 1, 81), (7, 1, 79)],
    [(0, 3, 78), (3, 1, 76), (4, 1, 74), (5, 1, 72), (6, 2, 69)],
    [(0, 1, 76), (1, 1, 79), (2, 1, 76), (3, 2, 72), (5, 1, 74), (6, 2, 76)],
    [(0, 1, 74), (1, 1, 71), (2, 1, 67), (3, 2, 71), (5, 1, 74), (6, 2, 79)],
    [(0, 1, 78), (1, 1, 76), (2, 1, 74), (3, 2, 72), (5, 1, 69), (6, 1, 72), (7, 1, 78)],
    [(0, 4, 79), (4, 1, 74), (5, 1, 71), (6, 2, 67)],
]
M_ALUMBRADO = [
    [(0, 1, 71), (1, 1, 74), (2, 2, 79), (4, 1, 78), (5, 1, 79), (6, 2, 74)],
    [(0, 1, 72), (1, 1, 74), (2, 2, 78), (4, 1, 76), (5, 1, 74), (6, 2, 69)],
    [(0, 1, 71), (1, 1, 74), (2, 2, 79), (4, 1, 81), (5, 1, 79), (6, 2, 83)],
    [(0, 2, 81), (2, 1, 78), (3, 1, 76), (4, 2, 74), (6, 2, 78)],
    [(0, 1, 79), (1, 1, 76), (2, 2, 72), (4, 1, 76), (5, 1, 79), (6, 2, 84)],
    [(0, 2, 83), (2, 1, 79), (3, 1, 74), (4, 2, 71), (6, 2, 74)],
    [(0, 1, 76), (1, 1, 78), (2, 2, 81), (4, 1, 78), (5, 1, 74), (6, 2, 72)],
    [(0, 3, 71), (3, 1, 74), (4, 4, 79)],
]
M_CHUCU = [
    [(0, 1, 74), (1, 1, 76), (2, 1, 74), (3, 1, 71), (4, 2, 67), (6, 1, 71), (7, 1, 74)],
    [(0, 2, 78), (2, 1, 76), (3, 1, 74), (4, 2, 72), (6, 2, 69)],
    [(0, 1, 71), (1, 1, 74), (2, 1, 79), (3, 1, 78), (4, 1, 79), (5, 1, 81), (6, 2, 83)],
    [(0, 2, 81), (2, 1, 78), (3, 1, 74), (4, 4, 76)],
    [(0, 1, 76), (1, 1, 76), (2, 1, 79), (3, 1, 76), (4, 2, 72), (6, 2, 76)],
    [(0, 1, 74), (1, 1, 74), (2, 1, 79), (3, 1, 74), (4, 2, 71), (6, 2, 67)],
    [(0, 1, 69), (1, 1, 72), (2, 1, 76), (3, 1, 74), (4, 1, 72), (5, 1, 69), (6, 2, 66)],
    [(0, 3, 67), (3, 1, 71), (4, 1, 74), (5, 1, 79), (6, 2, 79)],
]
M_PAPAYERA = [
    [(0, 2, 79), (2, 1, 78), (3, 1, 79), (4, 2, 74), (6, 2, 71)],
    [(0, 2, 72), (2, 1, 74), (3, 1, 76), (4, 2, 78), (6, 2, 74)],
    [(0, 1, 79), (1, 1, 79), (2, 2, 79), (4, 1, 81), (5, 1, 79), (6, 2, 78)],
    [(0, 2, 76), (2, 2, 74), (4, 4, 69)],
    [(0, 2, 76), (2, 1, 74), (3, 1, 72), (4, 2, 76), (6, 2, 79)],
    [(0, 2, 79), (2, 1, 74), (3, 1, 71), (4, 2, 74), (6, 2, 79)],
    [(0, 1, 81), (1, 1, 79), (2, 1, 78), (3, 1, 76), (4, 2, 74), (6, 2, 72)],
    [(0, 2, 71), (2, 2, 74), (4, 4, 67)],
]


def _hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _t(n):
    return np.arange(n) / SR


def _filtro(x, bajo=None, alto=None):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    if bajo:
        f[fr < bajo] = 0
    if alto:
        f[fr > alto] *= np.exp(-(fr[fr > alto] - alto) / (alto * 0.3))
    return np.fft.irfft(f, len(x))


def _poner(pista, sonido, seg, vol=1.0):
    i = int(seg * SR)
    fin = min(len(pista), i + len(sonido))
    if 0 <= i < len(pista):
        pista[i:fin] += sonido[: fin - i] * vol


def _norm(x):
    return x / max(1e-9, np.abs(x).max())


# ---------- instrumentos ----------

def acordeon(midi, dur, rng):
    n = int(dur * SR)
    t = _t(n)
    f0 = _hz(midi)
    s = np.zeros(n)
    for desafine in (-0.0035, 0.0035):
        f = f0 * (1 + desafine)
        for k in range(1, 9):
            if f * k > 9000:
                break
            s += np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) * (1 / k) * (0.6 if k % 2 == 0 else 1)
    return s * np.minimum(1, t / 0.018) * np.clip((dur - t) / 0.05, 0, 1) * (1 + 0.04 * np.sin(2 * np.pi * 5.5 * t))


def guitarra(midi, dur, rng, brillo=0.996):
    """Cuerda pulsada (Karplus-Strong): guitarra eléctrica limpia."""
    n = int(max(dur, 0.15) * SR) + int(0.25 * SR)
    p = max(2, int(round(SR / _hz(midi))))
    y = np.zeros(n + p + 1)
    y[:p] = rng.uniform(-1, 1, p)
    y[:p] -= y[:p].mean()
    for i in range(p, n + p, p):
        prev = y[i - p:i + 1]
        bloque = brillo * 0.5 * (prev[:-1] + prev[1:])
        fin = min(i + p, n + p)
        y[i:fin] = bloque[: fin - i]
    s = y[:n]
    t = _t(n)
    corte = np.clip((dur + 0.06 - t) / 0.06, 0, 1)  # el guitarrista apaga la cuerda
    return s * corte


def organo(midi, dur, rng):
    n = int(dur * SR)
    t = _t(n)
    f = _hz(midi) * (1 + 0.004 * np.sin(2 * np.pi * 6.3 * t))
    fase = 2 * np.pi * np.cumsum(f) / SR
    s = sum(a * np.sin(k * fase) for k, a in ((1, 1), (2, 0.8), (3, 0.55), (4, 0.45), (6, 0.25), (8, 0.18)))
    clic = np.exp(-t * 300) * rng.uniform(-1, 1, n) * 0.3
    return (s + clic) * np.minimum(1, t / 0.006) * np.clip((dur - t) / 0.03, 0, 1)


def trompeta(midi, dur, rng):
    n = int(dur * SR)
    t = _t(n)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.8 * t) * np.clip((t - 0.15) / 0.2, 0, 1)
    f = _hz(midi) * vib
    fase = 2 * np.pi * np.cumsum(f) / SR
    soplo = np.minimum(1, t / 0.04)  # al soplar, los armónicos se abren
    s = np.zeros(n)
    for k in range(1, 18):
        if _hz(midi) * k > 10000:
            break
        s += np.sin(k * fase) / k * np.exp(-k * 0.35 * (1.15 - soplo))
    return s * soplo * np.clip((dur - t) / 0.04, 0, 1)


def marimba(midi, dur, rng):
    n = int(max(dur, 0.4) * SR)
    t = _t(n)
    f = _hz(midi)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 22)
    return s * np.minimum(1, t / 0.002)


def campana(midi, dur, rng):
    n = int(0.9 * SR)
    t = _t(n)
    f = _hz(midi)
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in
            ((1, 1, 4), (2.76, 0.5, 7), (5.4, 0.25, 12), (8.93, 0.12, 18)))
    return s * np.minimum(1, t / 0.001)


def bajo(midi, dur):
    t = _t(int(dur * SR))
    f = _hz(midi)
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 4.5) * np.minimum(1, t / 0.005)


def golpe(f_ini, f_fin, dur, caida):
    t = _t(int(dur * SR))
    f = f_fin + (f_ini - f_fin) * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * caida)


def ruido(dur, caida, rng, ataque=0.002):
    t = _t(int(dur * SR))
    return rng.uniform(-1, 1, len(t)) * np.exp(-t * caida) * np.minimum(1, t / ataque)


def guiro(dur, rng):
    t = _t(int(dur * SR))
    estrias = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 70 * t))
    return rng.uniform(-1, 1, len(t)) * estrias * np.minimum(1, t / 0.01) * np.clip((dur - t) / 0.02, 0, 1)


def cencerro(dur=0.25):
    t = _t(int(dur * SR))
    s = np.sign(np.sin(2 * np.pi * 587 * t)) + np.sign(np.sin(2 * np.pi * 845 * t))
    return s * np.exp(-t * 18)


def cascabeles(rng, dur=0.25):
    t = _t(int(dur * SR))
    return ruido(dur, 14, rng) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t)))


# ---------- estilos ----------

def _componer_estilo(estilo, melodia, rng):
    bpm = BPM[estilo]
    sube = {"cumbia": 0, "chucu": 2, "papayera": 3, "marimba": 0}[estilo]  # tono de cada estilo
    ocho = 60 / bpm / 2
    compas = 8 * ocho
    total = len(ACORDES) * compas + 1.2
    n = int(total * SR)
    pistas = {k: np.zeros(n) for k in ("lead", "acomp", "bajo", "perc", "brillo", "agudo")}

    for c, acorde in enumerate(ACORDES):
        ini = c * compas
        notas = [x + sube for x in NOTAS_ACORDE[acorde]]
        raiz, quinta = (x + sube for x in BAJO[acorde])
        for (pos, dur, nota) in melodia[c]:
            nota += sube
            t0 = ini + pos * ocho
            d = dur * ocho * 0.95
            if estilo == "cumbia":
                _poner(pistas["lead"], acordeon(nota, d, rng), t0)
            elif estilo == "chucu":  # dos guitarras en terceras, como en los discos de antes
                _poner(pistas["lead"], guitarra(nota, d, rng), t0)
                _poner(pistas["lead"], guitarra(nota - (4 if (nota - sube) % 12 in (11, 4, 9) else 3), d, rng), t0, 0.6)
            elif estilo == "papayera":
                _poner(pistas["lead"], trompeta(nota, d, rng), t0)
                _poner(pistas["lead"], trompeta(nota - 12, d, rng), t0, 0.45)
            else:  # marimba con trémolo en las notas largas
                golpes = max(1, int(dur * 2)) if dur >= 2 else 1
                for g in range(golpes):
                    _poner(pistas["lead"], marimba(nota, d / golpes, rng), t0 + g * d / golpes, 1 if g == 0 else 0.7)
                if pos % 2 == 0:
                    _poner(pistas["agudo"], campana(nota + 12, d, rng), t0, 0.5)

        # acompañamiento en el contratiempo
        for pos in (1, 3, 5, 7):
            t0 = ini + pos * ocho
            for nota in notas:
                if estilo == "cumbia":
                    _poner(pistas["acomp"], acordeon(nota, ocho * 0.55, rng), t0)
                elif estilo == "chucu":
                    _poner(pistas["acomp"], organo(nota + 12, ocho * 0.6, rng), t0)
                elif estilo == "papayera":
                    _poner(pistas["acomp"], trompeta(nota, ocho * 0.5, rng), t0)
                else:
                    _poner(pistas["acomp"], marimba(nota, ocho * 0.5, rng), t0, 0.7)
        if estilo == "chucu":  # guitarra rítmica "chucu-chucu" en semicorcheas
            for k in range(16):
                if k % 4 in (1, 3):
                    for nota in notas:
                        _poner(pistas["brillo"], guitarra(nota + 12, ocho * 0.25, rng, 0.99), ini + k * ocho / 2,
                               0.9 if k % 4 == 1 else 0.6)

        # bajo
        _poner(pistas["bajo"], bajo(raiz, ocho * 3), ini)
        _poner(pistas["bajo"], bajo(quinta, ocho * 2), ini + 4 * ocho)
        _poner(pistas["bajo"], bajo(quinta if estilo != "papayera" else raiz, ocho), ini + 7 * ocho)

        # percusión
        for b in range(4):
            tb = ini + b * 2 * ocho
            if estilo == "papayera":
                if b in (0, 2):
                    _poner(pistas["perc"], golpe(110, 50, 0.4, 7), tb)  # bombo
                else:
                    _poner(pistas["brillo"], ruido(0.6, 5, rng), tb, 0.7)  # platillos
                _poner(pistas["perc"], _filtro(ruido(0.12, 35, rng), bajo=1500), tb + ocho, 0.5)  # redoblante
                continue
            if b in (0, 2):
                _poner(pistas["perc"], golpe(140, 60, 0.35, 9), tb)
            _poner(pistas["perc"], golpe(420, 260, 0.18, 22), tb + ocho, 0.45)
            if estilo == "cumbia":
                _poner(pistas["brillo"], ruido(ocho * 0.9, 9, rng, 0.03), tb, 0.9)
                _poner(pistas["brillo"], ruido(ocho * 0.4, 30, rng), tb + ocho, 0.6)
                _poner(pistas["brillo"], ruido(ocho * 0.4, 30, rng), tb + ocho * 1.5, 0.7)
                _poner(pistas["agudo"], cascabeles(rng), tb)
            elif estilo == "chucu":
                _poner(pistas["perc"], guiro(ocho * 0.8, rng), tb, 0.35)
                _poner(pistas["perc"], guiro(ocho * 0.3, rng), tb + ocho, 0.25)
                _poner(pistas["perc"], guiro(ocho * 0.3, rng), tb + ocho * 1.5, 0.25)
                _poner(pistas["agudo"], cencerro(), tb, 0.35)
            else:  # marimba
                _poner(pistas["perc"], guiro(ocho * 0.8, rng), tb, 0.3)
                _poner(pistas["perc"], guiro(ocho * 0.3, rng), tb + ocho, 0.25)
                _poner(pistas["agudo"], cascabeles(rng), tb + ocho, 0.5)

    filtros = {"lead": (None, 6000 if estilo != "papayera" else 7000), "acomp": (None, 3500),
               "brillo": (2000 if estilo != "chucu" else None, 9000), "agudo": (4000, None) if estilo in ("cumbia", "marimba") else (300, 4500)}
    for k, (lo, hi) in filtros.items():
        pistas[k] = _filtro(pistas[k], lo, hi)
    vol = {
        "cumbia": dict(lead=0.30, acomp=0.12, bajo=0.32, perc=0.30, brillo=0.14, agudo=0.10),
        "chucu": dict(lead=0.34, acomp=0.13, bajo=0.34, perc=0.30, brillo=0.14, agudo=0.06),
        "papayera": dict(lead=0.34, acomp=0.13, bajo=0.30, perc=0.32, brillo=0.07, agudo=0),
        "marimba": dict(lead=0.38, acomp=0.12, bajo=0.32, perc=0.28, brillo=0, agudo=0.10),
    }[estilo]
    mezcla = sum(v * _norm(pistas[k]) for k, v in vol.items() if v)
    return mezcla, pistas["lead"], total


def componer(ruta_wav, estilo="chucu", variante=None, semilla=None):
    """Crea ~20 s de música decembrina y la guarda en WAV. Devuelve la duración en segundos."""
    rng = np.random.default_rng(semilla)
    propias = {"cumbia": [M_PARRANDA, M_ALUMBRADO], "chucu": [M_CHUCU, M_PARRANDA],
               "papayera": [M_PAPAYERA, M_ALUMBRADO], "marimba": [M_ALUMBRADO, M_CHUCU]}[estilo]
    melodia = propias[variante if variante is not None else rng.integers(len(propias))]
    mezcla, lead, total = _componer_estilo(estilo, melodia, rng)
    n = len(mezcla)
    mezcla = np.tanh(_norm(mezcla) * (0.9 if estilo == "papayera" else 1.4))
    t = _t(n)
    mezcla *= np.minimum(1, t / 0.03) * np.clip((total - t) / 1.5, 0, 1)
    mezcla = _norm(mezcla) * 0.89
    ancho = 0.05 * np.roll(_norm(lead), 300)
    datos = (np.stack([mezcla + ancho, mezcla - ancho], axis=1) / 1.06 * 32767).astype(np.int16)
    with wave.open(str(ruta_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos.tobytes())
    return total
