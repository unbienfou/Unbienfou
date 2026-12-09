# -*- coding: utf-8 -*-
# Musique originale « La BD du soir » V2 — recette maison Karplus-Strong + nappe + cloches
# (famille musique.py, zéro droit). Tempo 100 BPM, 13 mesures = 31,2 s pour la V2 (31 s).
# Cloches synchronisées : bonsoir 5,0 s ; cartes à 5,33 / 9,0 / 12,67 / 16,33 / 20,0 / 23,67 s
# (frames 60, 64+44i @12 fps) ; final outro 28,3 s.
import math, wave, struct, os, random

FS = 44100
BPM = 100.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT          # 2.4 s
N_BARS = 13
DUR = N_BARS * BAR + 0.8
N = int(DUR * FS)

def f(n):
    return 440.0 * (2 ** (n / 12.0))

def note(name):
    table = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
    n, octv = name[:-1], int(name[-1])
    return table[n] + 12 * (octv - 4) - 9

mix = [0.0] * N

def add(sig, start_s):
    i0 = int(start_s * FS)
    ln = len(sig)
    for i in range(ln):
        j = i0 + i
        if 0 <= j < N:
            mix[j] += sig[i]

def karplus(freq, dur, vol=0.5, damp=0.996):
    n = int(dur * FS)
    p = max(2, int(FS / freq))
    rnd = random.Random(42)
    buf = [rnd.uniform(-1, 1) for _ in range(p)]
    out = [0.0] * n
    for i in range(n):
        x = buf[i % p]
        nx = buf[(i + 1) % p]
        buf[i % p] = damp * 0.5 * (x + nx)
        out[i] = x
    rel = int(0.02 * FS)
    m = min(rel, n)
    for i in range(m):
        out[i] *= i / rel
        out[n - 1 - i] *= i / rel
    return [s * vol for s in out]

random_phases = [random.Random(7).uniform(0, 6.28) for _ in range(8)]

def pad(freqs, dur, vol=0.16):
    n = int(dur * FS)
    atk = int(0.35 * FS); rls = int(0.5 * FS)
    out = [0.0] * n
    for k, fr in enumerate(freqs):
        ph = random_phases[k % len(random_phases)]
        w = 2 * math.pi * fr
        for i in range(n):
            t = i / FS
            env = 1.0
            if i < atk: env = i / atk
            if i > n - rls: env = (n - i) / rls
            out[i] += env * math.sin(w * t * (1.0 + 0.0015 * math.sin(2 * math.pi * 4.5 * t + k)) + ph)
    sc = vol / len(freqs) * 2.2
    return [s * sc for s in out]

def bell(freq, dur, vol=0.10):
    n = int(dur * FS)
    out = [0.0] * n
    w = 2 * math.pi * freq
    for i in range(n):
        t = i / FS
        e = math.exp(-3.2 * t)
        s = (math.sin(w * t)
             + 0.4 * math.sin(w * 2.01 * t) * math.exp(-6 * t)
             + 0.2 * math.sin(w * 3.02 * t) * math.exp(-8 * t))
        out[i] = s * e * vol
    return out

CHORDS = {
    'C': ([note('C3'), note('E3'), note('G3'), note('C4')], [note('C4'), note('G4'), note('C5'), note('E5')]),
    'G': ([note('G2'), note('B2'), note('D3'), note('G3')], [note('G4'), note('D5'), note('G5'), note('B4')]),
    'Am': ([note('A2'), note('C3'), note('E3'), note('A3')], [note('A4'), note('E5'), note('A4'), note('C5')]),
    'F': ([note('F2'), note('A2'), note('C3'), note('F3')], [note('F4'), note('C5'), note('F5'), note('A4')]),
}

# Mesure 0 : intro (nappe C + carillon d'accueil)
add(pad(CHORDS['C'][0], BAR * 1.05), 0)
add(bell(f(note('C6')), 2.5), 0.05)
add(bell(f(note('E6')), 1.6, vol=0.06), 0.55)

# Mesures 1-11 : theme (bonsoir + 6 cartes + pont vers l'outro)
PROG = ['C', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F', 'Am', 'F', 'C']
for bi, ch in enumerate(PROG):
    t0 = (1 + bi) * BAR
    padnotes, arp = CHORDS[ch]
    add(pad(padnotes, BAR * 1.05), t0)
    pattern = [0, 1, 2, 3, 1, 2, 3, 1]
    for k, pi in enumerate(pattern):
        add(karplus(f(arp[pi]), min(0.9, BEAT * 0.95), vol=0.42), t0 + k * BEAT / 2)

# Cloches synchronisees avec l'animation
add(bell(f(note('G6')), 1.4, vol=0.07), 5.0)    # bulle bonsoir complete
CARD_T = [5.33, 9.0, 12.67, 16.33, 20.0, 23.67]  # arrivee des 6 cartes
BELL_NOTES = ['G6', 'C6', 'E6', 'G5', 'C6', 'E6']
for t, nn in zip(CARD_T, BELL_NOTES):
    add(bell(f(note(nn)), 1.4, vol=0.08), t)
add(bell(f(note('C5')), 1.6, vol=0.07), 28.3)    # outro logo

# Mesure 12 : resolution finale
t0 = 12 * BAR
add(pad(CHORDS['C'][0], BAR * 1.3), t0)
for k, nn in enumerate(['C4', 'G4', 'E5', 'C5', 'G4', 'E4', 'C4']):
    add(karplus(f(note(nn)), 1.4, vol=0.34), t0 + k * BEAT)
add(bell(f(note('C6')), 3.0, vol=0.08), t0)

peak = max(abs(s) for s in mix)
g = 0.88 / peak
fade_in = int(0.35 * FS); fade_out = int(1.2 * FS)
out = []
for i, s in enumerate(mix):
    v = s * g
    if i < fade_in: v *= i / fade_in
    if i > N - fade_out: v *= (N - i) / fade_out
    out.append(int(max(-1, min(1, v)) * 32767))

path = os.environ.get("BD_MUSIQUE_OUT", "/home/user/ubf-bdsoir/bd-animee-musique.wav")
with wave.open(path, 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS)
    w.writeframes(struct.pack('<%dh' % len(out), *out))
sz = os.path.getsize(path)
rms = math.sqrt(sum((s / 32767.0) ** 2 for s in out[FS:int(3*FS)]) / (2 * FS))
print('duree:', round(len(out) / FS, 2), 's | taille:', sz, '=', round(sz / 1048576, 2), 'Mio | RMS 1-3s:', round(20 * math.log10(rms), 1), 'dBFS')
