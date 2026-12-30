#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Musique originale du film « Un bien fou pour votre entreprise » (24,0 s).
Recette maison zéro droit (leçon bdsoir 7/12) : piano Karplus-Strong + nappe
de cordes + clochettes + percussions son-design, 100 % synthèse Python,
seeds fixes => déterministe. 120 BPM (beat 0,5 s) : toutes les frontières de
plans du storyboard (0 / 3,5 / 7 / 11,5 / 15,5 / 19,5 / 24) tombent sur la
grille. Mix broadcast : RMS ≈ -14 dBFS, peak ≤ 0,95, fondu entrée 0,3 s /
sortie 1,2 s (le film boucle dans le crème, la musique retombe avant la fin).

Alignements image/son :
  0,05  cloche C6            ouverture plan 1
  3,50  cloche G5            plan 2
  4,30  sourd (dossier qui se pose)
  7,00  cloche E6            plan 3
  8,0 / 8,5 / 9,0  clochettes (les 3 cartes VÉRIFIÉ·SOURCÉ se posent)
  11,50 cloche C6            plan 4
  15,50 cloche E6 + sourd    plan 5 (odometer punch)
  19,50 cloche G5            plan 6
  20,50 sourd (tampon) — accord final tenu
  22,00 résolution C majeur + cloche, retour au calme

Usage : python musique_film.py [sortie.wav]
"""
import math, wave, struct, os, random, sys

FS = 44100
BPM = 120.0
BEAT = 60.0 / BPM      # 0,5 s
BAR = 4 * BEAT         # 2,0 s
DUR = 24.0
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

def sourd(vol=0.5):
    """Percussion son-design : corde grave très amortie (impact/chute)."""
    return karplus(f(note('C2')), 0.38, vol=vol, damp=0.90)

CHORDS = {
    'C': ([note('C3'), note('E3'), note('G3'), note('C4')], [note('C4'), note('G4'), note('C5'), note('E5')]),
    'G': ([note('G2'), note('B2'), note('D3'), note('G3')], [note('G4'), note('D5'), note('G5'), note('B4')]),
    'Am': ([note('A2'), note('C3'), note('E3'), note('A3')], [note('A4'), note('E5'), note('A4'), note('C5')]),
    'F': ([note('F2'), note('A2'), note('C3'), note('F3')], [note('F4'), note('C5'), note('F5'), note('A4')]),
}
PROG = ['C', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F', 'C', 'G', 'F', 'C']

# Nappe + arpèges sur la grille (1 accord par mesure de 2 s)
for bi, ch in enumerate(PROG):
    t0 = bi * BAR
    padnotes, arp = CHORDS[ch]
    add(pad(padnotes, BAR * 1.05), t0)
    if bi >= 2:  # build après l'atterrissage du dossier (4 s)
        pattern = [0, 1, 2, 3, 1, 2, 3, 1]
        for k, pi in enumerate(pattern):
            add(karplus(f(arp[pi]), min(0.45, BEAT * 0.9), vol=0.40), t0 + k * BEAT / 2)

# Piano intro (mesures 0-1, question du plan 1)
add(karplus(f(note('C4')), 1.2, vol=0.30), 0.0)
add(karplus(f(note('G4')), 1.2, vol=0.28), 1.0)

# Clochettes sur les débuts de plans
add(bell(f(note('C6')), 2.5, 0.10), 0.05)
add(bell(f(note('G5')), 1.8, 0.07), 3.5)
add(bell(f(note('E6')), 1.8, 0.07), 7.0)
add(bell(f(note('C6')), 1.8, 0.07), 11.5)
add(bell(f(note('E6')), 1.8, 0.08), 15.5)
add(bell(f(note('G5')), 1.8, 0.07), 19.5)

# Percussions son-design alignées image
add(sourd(0.55), 4.30)   # le dossier se pose
add(sourd(0.50), 15.50)  # punch odomètre
add(sourd(0.60), 20.50)  # tampon ✓

# Clochettes des 3 cartes (plan 3)
add(bell(f(note('E6')), 0.9, 0.07), 8.0)
add(bell(f(note('G6')), 0.9, 0.06), 8.5)
add(bell(f(note('C7')), 1.1, 0.05), 9.0)

# Outro : résolution C majeur, retour au calme (mesure 11, 22 s)
add(pad(CHORDS['C'][0], BAR * 1.4, vol=0.18), 22.0)
for k, nn in enumerate(['C4', 'G4', 'E5']):
    add(karplus(f(note(nn)), 1.6, vol=0.32), 22.0 + k * BEAT)
add(bell(f(note('C6')), 2.8, 0.09), 22.05)

# ─── Mixage broadcast ──────────────────────────────────────────────────
peak = max(abs(s) for s in mix)
rms = math.sqrt(sum(s * s for s in mix[2 * FS:22 * FS]) / (20 * FS))
target = 10 ** (-15 / 20.0)          # -15 dBFS (genou doux ensuite)
g = target / rms if rms > 0 else 0.88 / peak
SOFT = 0.80                          # limiteur à genou doux au-dessus de 0,80
def limit(v):
    a = abs(v)
    if a > SOFT:
        a = SOFT + (1.0 - SOFT) * math.tanh((a - SOFT) / (1.0 - SOFT))
    return (a if v >= 0 else -a)
fade_in = int(0.3 * FS); fade_out = int(1.2 * FS)
out = []
for i, s in enumerate(mix):
    v = limit(s * g)
    if i < fade_in: v *= i / fade_in
    if i > N - fade_out: v *= (N - i) / fade_out
    out.append(int(max(-1, min(1, v)) * 32767))

path = sys.argv[1] if len(sys.argv) > 1 else "musique-film.wav"
with wave.open(path, 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS)
    w.writeframes(struct.pack('<%dh' % len(out), *out))
sz = os.path.getsize(path)
rms_o = math.sqrt(sum((s / 32767.0) ** 2 for s in out[2 * FS:22 * FS]) / (20 * FS))
pk_o = max(abs(s) for s in out) / 32767.0
print('duree:', round(len(out) / FS, 2), 's | taille:', round(sz / 1048576, 2), 'Mio | '
      'RMS 2-22s:', round(20 * math.log10(rms_o), 1), 'dBFS | peak:',
      round(20 * math.log10(pk_o), 1), 'dBFS')
