"""Trascrive un video YouTube in un file di testo pulito.

Uso:  python trascrivi.py <link>   (oppure trascrivi.bat <link>)

1. Prova i sottotitoli MANUALI (prima italiano, poi inglese). Quelli automatici di YouTube si saltano.
2. Se mancano, scarica solo l'audio e lo trascrive con Whisper large-v3 sulla scheda video NVIDIA (CUDA).
   Se la scheda NVIDIA non c'e' o CUDA non funziona, usa il processore (CPU): funziona, ma e' molto piu' lento.
3. Salva il testo in .md (titolo, canale, durata, metodo) in ..\\wiki\\fonti\\ e cancella i file temporanei.

Requisiti: yt-dlp e ffmpeg (winget), pip install faster-whisper numpy.
"""
import glob
import json
import os
import re
import shutil
import site
import subprocess
import sys
import tempfile
import time
from datetime import date

CARTELLA_FONTI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wiki", "fonti")
WINGET_LINKS = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links")


def programma(nome):
    """Trova yt-dlp/ffmpeg anche se il PATH non è ancora aggiornato dopo l'installazione."""
    trovato = shutil.which(nome) or shutil.which(os.path.join(WINGET_LINKS, nome + ".exe"))
    if not trovato:
        pacchetti = os.path.join(os.path.dirname(WINGET_LINKS), "Packages")
        candidati = sorted(glob.glob(os.path.join(pacchetti, "*", "**", nome + ".exe"), recursive=True))
        trovato = candidati[0] if candidati else None
    if not trovato:
        sys.exit(f"Non trovo {nome}. Installalo con winget.")
    return trovato


YTDLP = programma("yt-dlp")
FFMPEG_DIR = os.path.dirname(programma("ffmpeg"))


def ytdlp(*argomenti, cartella=None):
    r = subprocess.run([YTDLP, "--no-warnings", "--ffmpeg-location", FFMPEG_DIR, *argomenti],
                       cwd=cartella, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[-500:])
    return r.stdout


def scegli_lingua(sottotitoli):
    """Restituisce il codice dei sottotitoli manuali da usare (it, poi en), oppure None."""
    for prefisso in ("it", "en"):
        for codice in sottotitoli:
            if codice == prefisso or codice.startswith(prefisso + "-"):
                return codice
    return None


def pulisci_srt(testo):
    righe, ultima = [], None
    for riga in testo.splitlines():
        riga = riga.strip()
        if not riga or riga.isdigit() or "-->" in riga:
            continue
        riga = re.sub(r"<[^>]+>|\{[^}]+\}", "", riga).strip()
        if riga and riga != ultima:
            righe.append(riga)
            ultima = riga
    return " ".join(righe)


def a_paragrafi(testo, frasi_per_paragrafo=6):
    frasi = re.split(r"(?<=[.!?])\s+", testo.strip())
    return "\n\n".join(" ".join(frasi[i:i + frasi_per_paragrafo]) for i in range(0, len(frasi), frasi_per_paragrafo))


def whisper(file_audio):
    # Rende visibili le librerie CUDA installate con pip (nvidia-cublas, nvidia-cudnn).
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
            os.add_dll_directory(d)
            os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
    import numpy as np
    from faster_whisper import WhisperModel
    # L'audio lo decodifica FFmpeg (16 kHz, mono): la libreria "av" 19 non è compatibile con faster-whisper 1.2.1.
    grezzo = subprocess.run([os.path.join(FFMPEG_DIR, "ffmpeg"), "-nostdin", "-i", file_audio, "-f", "s16le",
                             "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    suono = np.frombuffer(grezzo, np.int16).astype(np.float32) / 32768.0

    def trascrivi_con(device, compute_type):
        modello = WhisperModel("large-v3", device=device, compute_type=compute_type)
        # condition_on_previous_text=False evita le frasi ripetute in loop e la perdita di punteggiatura.
        segmenti, info = modello.transcribe(suono, vad_filter=True, beam_size=5, condition_on_previous_text=False)
        pezzi, ultima = [], None
        for s in segmenti:  # i segmenti si calcolano qui: anche gli errori di CUDA arrivano qui
            t = s.text.strip()
            if t and t != ultima:
                pezzi.append(t)
                ultima = t
        # Un paragrafo ogni 8 segmenti: leggibile anche se manca la punteggiatura.
        return "\n\n".join(" ".join(pezzi[i:i + 8]) for i in range(0, len(pezzi), 8)), info.language

    if cuda_disponibile():
        try:
            testo, lingua = trascrivi_con("cuda", "float16")
            return testo, lingua, "GPU"
        except Exception as e:
            print(f"AVVISO: la scheda NVIDIA (CUDA) non funziona ({type(e).__name__}): "
                  "uso il processore (CPU), molto piu' lento.", file=sys.stderr, flush=True)
    else:
        print("AVVISO: nessuna scheda NVIDIA (CUDA) trovata: uso il processore (CPU), molto piu' lento "
              "(un video lungo puo' richiedere molto tempo).", file=sys.stderr, flush=True)
    testo, lingua = trascrivi_con("cpu", "int8")
    return testo, lingua, "CPU"


def cuda_disponibile():
    """True se faster-whisper (ctranslate2) vede almeno una scheda NVIDIA con CUDA."""
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def nome_file(titolo):
    base = re.sub(r"[^\w\s-]", "", titolo, flags=re.UNICODE).strip()
    base = re.sub(r"\s+", "-", base)[:70] or "video"
    # .md e non .txt: Obsidian apre e collega solo i file .md (il contenuto resta testo semplice).
    return f"{date.today().isoformat()}-youtube-{base}.md"


def durata_leggibile(secondi):
    secondi = int(secondi or 0)
    h, m, s = secondi // 3600, secondi % 3600 // 60, secondi % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main():
    if len(sys.argv) < 2:
        sys.exit("Uso: trascrivi <link YouTube>")
    link = sys.argv[1]
    inizio = time.time()
    info = json.loads(ytdlp("--dump-single-json", "--skip-download", "--no-playlist", link))
    titolo, canale = info.get("title", "senza titolo"), info.get("channel") or info.get("uploader", "")
    lingua = scegli_lingua(info.get("subtitles") or {})

    with tempfile.TemporaryDirectory(prefix="trascrivi-") as tmp:
        if lingua:
            ytdlp("--skip-download", "--no-playlist", "--write-subs", "--sub-langs", lingua,
                  "--convert-subs", "srt", "-o", "video.%(ext)s", link, cartella=tmp)
            srt = glob.glob(os.path.join(tmp, "*.srt"))
            if not srt:
                raise RuntimeError("Sottotitoli annunciati ma non scaricati")
            with open(srt[0], encoding="utf-8", errors="replace") as f:
                testo = pulisci_srt(f.read())
            metodo = f"sottotitoli manuali ({lingua})"
        else:
            ytdlp("-x", "--audio-format", "mp3", "--no-playlist", "-o", "audio.%(ext)s", link, cartella=tmp)
            testo, lingua_rilevata, dove = whisper(os.path.join(tmp, "audio.mp3"))
            metodo = f"Whisper large-v3 su {dove} (lingua rilevata: {lingua_rilevata})"
    # La cartella temporanea (con l'audio) viene cancellata qui.

    os.makedirs(CARTELLA_FONTI, exist_ok=True)
    percorso = os.path.join(CARTELLA_FONTI, nome_file(titolo))
    secondi = time.time() - inizio
    with open(percorso, "w", encoding="utf-8") as f:
        f.write(f"Titolo: {titolo}\nCanale: {canale}\nLink: {link}\n"
                f"Durata: {durata_leggibile(info.get('duration'))}\nMetodo: {metodo}\n"
                f"Trascritto il: {date.today().isoformat()} (in {secondi:.0f} s)\n\n---\n\n")
        f.write((testo if "\n\n" in testo else a_paragrafi(testo)) + "\n")
    print(f"FATTO in {secondi:.0f} s | {metodo} | {len(testo.split())} parole")
    print(percorso)


if __name__ == "__main__":
    main()
