"""Montage de la vidéo de présentation : images (slides, code, app) calées sur les 14 audios."""
import subprocess
from pathlib import Path

ICI = Path(__file__).parent
IMG, AUD, TMP = ICI / "img", ICI / "audio_humain", ICI / "tmp"
TMP.mkdir(exist_ok=True)
PAUSE = 1.2  # silence entre deux séquences
TEMPO = 1.0  # le débit est déjà ajusté phrase par phrase dans humanize.py

PLAN = {
    1: [("slide-01", .35), ("slide-02", .65)],
    2: [("slide-03", .5), ("repo_arbo", .5)],
    3: [("code_download", .6), ("slide-04", .4)],
    4: [("code_nettoyer", 1.0)],
    5: [("code_main_prep", .6), ("slide-05", .4)],
    6: [("slide-06", .5), ("slide-07", .5)],
    7: [("slide-08", .35), ("code_features", .65)],
    8: [("slide-09", .5), ("code_split", .5)],
    9: [("slide-10", .5), ("slide-11", .5)],
    10: [("code_modeles", .4), ("slide-12", .6)],
    11: [("slide-13", .6), ("code_quantile", .4)],
    12: [("code_app_cache", .2), ("code_app", .25), ("app1_form", .2), ("app3_piscine", .15), ("app4_marche", .1), ("app5_modele", .1)],
    13: [("readme", .6), ("repo_arbo", .4)],
    14: [("slide-15", .5), ("slide-16", .5)],
}


def duree(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))


parts = []
for seq, plan in PLAN.items():
    audio = AUD / f"seq{seq:02d}.wav"
    d = duree(audio) / TEMPO + PAUSE
    liste = TMP / f"seq{seq:02d}.txt"
    lignes = []
    for nom, frac in plan:
        lignes += [f"file '{(IMG / (nom + '.png')).resolve()}'", f"duration {d * frac:.3f}"]
    lignes.append(f"file '{(IMG / (plan[-1][0] + '.png')).resolve()}'")
    liste.write_text("\n".join(lignes))
    out = TMP / f"seq{seq:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(liste), "-i", str(audio),
                    "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur={PAUSE}", "-vf", "scale=1920:1080,format=yuv420p,fps=12",
                    "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "20",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", f"{d:.3f}", str(out)], check=True)
    parts.append(out)
    print(f"séquence {seq:02d} : {d:.1f} s")

(TMP / "all.txt").write_text("\n".join(f"file '{p.resolve()}'" for p in parts))
final = ICI / "Presentation_Projet_IA_AirBnB.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(TMP / "all.txt"), "-c", "copy",
                "-movflags", "+faststart", str(final)], check=True)
print("vidéo :", final, f"{duree(final) / 60:.1f} min")
