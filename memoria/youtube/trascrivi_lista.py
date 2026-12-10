"""Trascrive in fila tutti i video di una lista (un ID o link per riga, # = commento).
Uso: python trascrivi_lista.py <lista.txt>
Salta i video già trascritti (stesso link nella cartella fonti), riprova una volta in caso di errore.
"""
import glob
import os
import subprocess
import sys
import time

QUI = os.path.dirname(os.path.abspath(__file__))
FONTI = os.path.join(os.path.dirname(QUI), "wiki", "fonti")


def gia_fatto(link):
    for f in glob.glob(os.path.join(FONTI, "*.md")):
        with open(f, encoding="utf-8", errors="replace") as h:
            if link in h.read(600):
                return True
    return False


righe = [r.strip() for r in open(sys.argv[1], encoding="utf-8") if r.strip() and not r.startswith("#")]
inizio = time.time()
for n, r in enumerate(righe, 1):
    link = r if r.startswith("http") else f"https://www.youtube.com/watch?v={r}"
    if gia_fatto(link):
        print(f"[{n}/{len(righe)}] già fatto: {link}", flush=True)
        continue
    for tentativo in (1, 2):
        p = subprocess.run([sys.executable, os.path.join(QUI, "trascrivi.py"), link],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        righe_out = [x for x in p.stdout.splitlines() if x.strip()]
        if p.returncode == 0:
            print(f"[{n}/{len(righe)}] {righe_out[0] if righe_out else 'ok'} | {link}", flush=True)
            break
        errore = (p.stderr.strip().splitlines() or ["errore sconosciuto"])[-1]
        print(f"[{n}/{len(righe)}] ERRORE (tentativo {tentativo}) {link}: {errore[:200]}", flush=True)
        time.sleep(20)
print(f"FINE in {(time.time() - inizio) / 60:.0f} minuti", flush=True)
