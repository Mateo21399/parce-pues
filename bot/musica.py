"""Música decembrina ORIGINAL hecha por el programa (cumbia tropical con acordeón y cascabeles).
La componemos aquí mismo, así que no tiene derechos de autor de nadie y Instagram no la silencia."""
import wave

import numpy as np

SR = 44100
BPM = 100
OCHO = 60 / BPM / 2  # duración de una corchea (segundos)

# Acordes por compás (sol mayor) y melodía: (inicio en corcheas, duración en corcheas, nota MIDI)
ACORDES = ["G", "D", "G", "D", "C", "G", "D", "G"]
NOTAS_ACORDE = {"G": [55, 59, 62], "D": [54, 57, 62], "C": [55, 60, 64]}
BAJO = {"G": (43, 50), "D": (38, 45), "C": (48, 43)}
MELODIAS = [
    [  # "La parranda"
        [(0, 1, 74), (1, 1, 71), (2, 1, 74), (3, 2, 79), (5, 1, 78), (6, 2, 76)],
        [(0, 1, 74), (1, 1, 72), (2, 1, 71), (3, 1, 69), (4, 3, 78), (7, 1, 74)],
        [(0, 2, 71), (2, 1, 74), (3, 2, 79), (5, 1, 79), (6, 1, 81), (7, 1, 79)],
        [(0, 3, 78), (3, 1, 76), (4, 1, 74), (5, 1, 72), (6, 2, 69)],
        [(0, 1, 76), (1, 1, 79), (2, 1, 76), (3, 2, 72), (5, 1, 74), (6, 2, 76)],
        [(0, 1, 74), (1, 1, 71), (2, 1, 67), (3, 2, 71), (5, 1, 74), (6, 2, 79)],
        [(0, 1, 78), (1, 1, 76), (2, 1, 74), (3, 2, 72), (5, 1, 69), (6, 1, 72), (7, 1, 78)],
        [(0, 4, 79), (4, 1, 74), (5, 1, 71), (6, 2, 67)],
    ],
    [  # "El alumbrado"
        [(0, 1, 71), (1, 1, 74), (2, 2, 79), (4, 1, 78), (5, 1, 79), (6, 2, 74)],
        [(0, 1, 72), (1, 1, 74), (2, 2, 78), (4, 1, 76), (5, 1, 74), (6, 2, 69)],
        [(0, 1, 71), (1, 1, 74), (2, 2, 79), (4, 1, 81), (5, 1, 79), (6, 2, 83)],
        [(0, 2, 81), (2, 1, 78), (3, 1, 76), (4, 2, 74), (6, 2, 78)],
        [(0, 1, 79), (1, 1, 76), (2, 2, 72), (4, 1, 76), (5, 1, 79), (6, 2, 84)],
        [(0, 2, 83), (2, 1, 79), (3, 1, 74), (4, 2, 71), (6, 2, 74)],
        [(0, 1, 76), (1, 1, 78), (2, 2, 81), (4, 1, 78), (5, 1, 74), (6, 2, 72)],
        [(0, 3, 71), (3, 1, 74), (4, 4, 79)],
    ],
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


def _poner(pista, sonido, seg):
    i = int(seg * SR)
    fin = min(len(pista), i + len(sonido))
    if i < len(pista):
        pista[i:fin] += sonido[: fin - i]


def _acordeon(midi, dur, rng):
    n = int(dur * SR)
    t = _t(n)
    f0 = _hz(midi)
    s = np.zeros(n)
    for desafine in (-0.0035, 0.0035):  # dos lengüetas un poco desafinadas: suena a acordeón
        f = f0 * (1 + desafine)
        for k in range(1, 9):
            if f * k > 9000:
                break
            s += np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) * (1 / k) * (0.6 if k % 2 == 0 else 1)
    ataque = np.minimum(1, t / 0.018)
    salida = np.clip((dur - t) / 0.05, 0, 1)
    return s * ataque * salida * (1 + 0.04 * np.sin(2 * np.pi * 5.5 * t))


def _bajo(midi, dur):
    t = _t(int(dur * SR))
    f = _hz(midi)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)
    return s * np.exp(-t * 4.5) * np.minimum(1, t / 0.005)


def _golpe(f_ini, f_fin, dur, caida):
    t = _t(int(dur * SR))
    f = f_fin + (f_ini - f_fin) * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * caida)


def _ruido(dur, caida, rng, ataque=0.002):
    t = _t(int(dur * SR))
    return rng.uniform(-1, 1, len(t)) * np.exp(-t * caida) * np.minimum(1, t / ataque)


def componer(ruta_wav, variante=None, semilla=None):
    """Crea ~19 s de cumbia decembrina y la guarda en WAV. Devuelve la duración en segundos."""
    rng = np.random.default_rng(semilla)
    melodia = MELODIAS[variante if variante is not None else rng.integers(len(MELODIAS))]
    compas = 8 * OCHO
    total = len(ACORDES) * compas + 1.2
    n = int(total * SR)
    acordeon, vamp, bajo, perc, guacha, cascabel = (np.zeros(n) for _ in range(6))

    for c, acorde in enumerate(ACORDES):
        ini = c * compas
        for (pos, dur, nota) in melodia[c]:
            _poner(acordeon, _acordeon(nota, dur * OCHO * 0.95, rng) * (1.0 if pos % 2 == 0 else 0.85),
                   ini + pos * OCHO)
        for pos in (1, 3, 5, 7):  # el acordeón "marcando" en el contratiempo
            for nota in NOTAS_ACORDE[acorde]:
                _poner(vamp, _acordeon(nota, OCHO * 0.55, rng), ini + pos * OCHO)
        raiz, quinta = BAJO[acorde]
        _poner(bajo, _bajo(raiz, OCHO * 3), ini)
        _poner(bajo, _bajo(quinta, OCHO * 2), ini + 4 * OCHO)
        _poner(bajo, _bajo(quinta, OCHO), ini + 7 * OCHO)
        for b in range(4):
            tb = ini + b * 2 * OCHO
            if b in (0, 2):
                _poner(perc, _golpe(140, 60, 0.35, 9) * 1.0, tb)  # tambora
            _poner(perc, _golpe(420, 260, 0.18, 22) * 0.45, tb + OCHO)  # llamador
            # guacharaca: "chaaa-chi-chi"
            _poner(guacha, _ruido(OCHO * 0.9, 9, rng, 0.03) * 0.9, tb)
            _poner(guacha, _ruido(OCHO * 0.4, 30, rng) * 0.6, tb + OCHO)
            _poner(guacha, _ruido(OCHO * 0.4, 30, rng) * 0.7, tb + OCHO * 1.5)
            # cascabeles de navidad
            sc = _ruido(0.25, 14, rng) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * _t(int(0.25 * SR)))))
            _poner(cascabel, sc, tb)

    acordeon = _filtro(acordeon, alto=4500)
    vamp = _filtro(vamp, alto=3000)
    guacha = _filtro(guacha, bajo=2500, alto=8000)
    cascabel = _filtro(cascabel, bajo=6500)
    mezcla = (0.30 * acordeon / max(1e-9, np.abs(acordeon).max())
              + 0.12 * vamp / max(1e-9, np.abs(vamp).max())
              + 0.32 * bajo / max(1e-9, np.abs(bajo).max())
              + 0.30 * perc / max(1e-9, np.abs(perc).max())
              + 0.14 * guacha / max(1e-9, np.abs(guacha).max())
              + 0.10 * cascabel / max(1e-9, np.abs(cascabel).max()))
    mezcla = np.tanh(mezcla * 1.6)
    t = _t(n)
    mezcla *= np.minimum(1, t / 0.03) * np.clip((total - t) / 1.5, 0, 1)
    mezcla = mezcla / np.abs(mezcla).max() * 0.89
    # estéreo con un poquito de amplitud para el acordeón
    izq = mezcla + 0.04 * np.roll(acordeon, 300) / max(1e-9, np.abs(acordeon).max())
    der = mezcla - 0.04 * np.roll(acordeon, 300) / max(1e-9, np.abs(acordeon).max())
    datos = (np.stack([izq, der], axis=1) / 1.05 * 32767).astype(np.int16)
    with wave.open(str(ruta_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos.tobytes())
    return total
