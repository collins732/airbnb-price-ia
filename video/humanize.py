"""Rend la narration plus naturelle : vraies pauses entre les phrases, petites pauses aux virgules,
variations de volume et de débit d'une phrase à l'autre, léger « bruit de pièce » au lieu de silences numériques.
Entrée : audio/seqNN.mp3  →  Sortie : audio_humain/seqNN.wav
"""
import subprocess
from pathlib import Path
import numpy as np

ICI = Path(__file__).parent
SRC, DST = ICI / "audio", ICI / "audio_humain"
DST.mkdir(exist_ok=True)
SR = 44100
rng = np.random.default_rng(7)


def lire(f):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32).copy()


def tempo(x, t):
    """Change le débit sans changer la hauteur de voix (atempo de ffmpeg)."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", f"atempo={t:.3f}", "-f", "f32le", "-"], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


def silences(x):
    """Repère les silences (fenêtres de 10 ms sous -38 dB du pic)."""
    hop = SR // 100
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    seuil = rms.max() * 10 ** (-38 / 20)
    calme = rms < seuil
    runs, i = [], 0
    while i < n:
        if calme[i]:
            j = i
            while j < n and calme[j]:
                j += 1
            runs.append((i * hop, j * hop))
            i = j
        else:
            i += 1
    return runs


def bruit(n):
    return (rng.standard_normal(n) * 10 ** (-62 / 20)).astype(np.float32)


def fondu(seg, ms=25):
    k = min(len(seg) // 2, int(SR * ms / 1000))
    if k > 0:
        r = np.linspace(0, 1, k, dtype=np.float32)
        seg[:k] *= r
        seg[-k:] *= r[::-1]
    return seg


import json
SCRIPT = json.load(open(ICI.parent / "slides" / "script_narration.json"))

for f in sorted(SRC.glob("seq*.mp3")):
    x = lire(f)
    texte = SCRIPT[int(f.stem[3:]) - 1]["texte"]
    n_phr = texte.count(".") + texte.count("?") - 1          # la dernière phrase finit le fichier
    n_virg = texte.count(",") + texte.count(":")
    runs = [(a, b) for a, b in silences(x) if (b - a) >= 0.12 * SR and a > 0 and b < len(x)]
    par_duree = sorted(runs, key=lambda r: r[1] - r[0], reverse=True)
    fins = set(par_duree[:max(0, n_phr)])                    # les plus longs silences = fins de phrase
    virg = set(r for r in par_duree[len(fins):len(fins) + n_virg] if (r[1] - r[0]) >= 0.15 * SR)
    # on coupe uniquement aux fins de phrase ; aux virgules on ajoute juste un petit silence
    phrases, debut, extra_virg = [], 0, []
    for a, b in sorted(fins | virg):
        m = (a + b) // 2
        if (a, b) in fins:
            phrases.append((debut, m)); debut = m
        else:
            extra_virg.append(m)
    phrases.append((debut, len(x)))
    morceaux = []
    for k, (d0, d1) in enumerate(phrases):
        seg = x[d0:d1].copy()
        # petites pauses aux virgules, à l'intérieur de la phrase
        insert = [m - d0 for m in extra_virg if d0 < m < d1]
        if insert:
            parts, p0 = [], 0
            for m in insert:
                parts += [seg[p0:m], np.zeros(int(SR * rng.uniform(0.06, 0.18)), dtype=np.float32)]
                p0 = m
            parts.append(seg[p0:])
            seg = np.concatenate(parts)
        # débit et volume propres à chaque phrase
        seg = tempo(seg, rng.uniform(0.92, 0.99))
        seg = fondu(seg, 15) * rng.uniform(0.86, 1.08)
        morceaux.append(seg)
        if k < len(phrases) - 1:
            pause = rng.uniform(0.40, 0.75)
            if rng.random() < 0.2:
                pause += rng.uniform(0.25, 0.45)
            morceaux.append(np.zeros(int(SR * pause), dtype=np.float32))
    y = np.concatenate(morceaux)
    y = y + bruit(len(y))
    y = np.clip(y / max(1e-6, np.abs(y).max()) * 0.89, -1, 1)
    out = DST / (f.stem + ".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", str(out)], input=y.astype(np.float32).tobytes(), check=True)
    print(f"{f.stem}: {len(x) / SR:5.1f} s -> {len(y) / SR:5.1f} s  ({len(fins)} fins de phrase, {len(extra_virg)} virgules)")
