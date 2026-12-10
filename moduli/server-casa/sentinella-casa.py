"""Sentinella delle automazioni di casa: solo controlli, non cambia nulla.

Pensata per girare ogni 15 minuti con un'attivita' pianificata (vedi crea-attivita.ps1).
Legge le impostazioni da config.json, nella stessa cartella (si copia da config.example.json).
Ogni controllo parte solo se e' configurato e se i file che gli servono ci sono:

 1. dati del Lab aggiornati       se "lab.dati" punta a un file dati.json (vedi README, formato dei dati)
 2. termostato in automatico      se c'e' "termostato.id" e il file delle chiavi Tuya (libreria tinytuya)
 3. caldaia che non scalda        termostato in riscaldamento da N minuti ma i sensori scelti non salgono
 4. attivita' finite con errore   attivita' pianificate di Windows che iniziano con "prefisso_attivita"
 5. righe ERRORE nei registri     file elencati in "registri"
 6. programma della caldaia       se "programma_caldaia.registro" esiste (es. dal pacchetto termostato-turni)
 7. stanze troppo fredde          stanze in "stanze" con un sensore del Lab e una soglia minima

I problemi trovati vanno nel file "avvisi" (stato attuale, Vegapunk lo legge al primo messaggio)
e in sentinella.log (una riga quando un problema compare e una quando sparisce).

Uso:
  python sentinella-casa.py                      controllo normale
  python sentinella-casa.py --prova              stampa i problemi e non scrive niente
  python sentinella-casa.py --config altro.json  usa un altro file di impostazioni
"""
import argparse, datetime as dt, json, os, subprocess, sys

QUI = os.path.dirname(os.path.abspath(__file__))
SENZA_FINESTRA = 0x08000000 if os.name == 'nt' else 0
ora = dt.datetime.now()


def percorso(p):
    """Percorso dal config: %USERPROFILE% e ~ vengono espansi, i percorsi relativi partono da questa cartella."""
    if not p:
        return None
    p = os.path.expanduser(os.path.expandvars(p))
    return p if os.path.isabs(p) else os.path.join(QUI, p)


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True,
                          timeout=90, creationflags=SENZA_FINESTRA).stdout


def leggi_lab(cfg, problemi):
    """Dati del Lab, se configurato e presente. Senza Lab restituisce None e i controlli collegati si saltano."""
    lab_cfg = cfg.get('lab') or {}
    f = percorso(lab_cfg.get('dati'))
    if not f or not os.path.exists(f):
        return None
    try:
        lab = json.load(open(f, encoding='utf-8'))
        agg = dt.datetime.fromisoformat(lab['aggiornato']).replace(tzinfo=None)
        if ora - agg > dt.timedelta(minutes=lab_cfg.get('vecchio_dopo_minuti', 10)):
            problemi['lab'] = f'dati del Lab fermi dalle {agg:%d/%m %H:%M}'
        return lab
    except Exception as e:
        problemi['lab'] = f'dati del Lab illeggibili ({type(e).__name__})'
        return None


def temperature(lab):
    return {a.get('id'): a.get('temperatura') for a in (lab or {}).get('apparecchi', [])}


def controlla_termostato(cfg, lab, stato, problemi):
    t_cfg = cfg.get('termostato') or {}
    chiavi = percorso(t_cfg.get('chiavi_tuya'))
    if not t_cfg.get('id') or not chiavi or not os.path.exists(chiavi):
        return
    try:
        import tinytuya
        c = json.load(open(chiavi, encoding='utf-8'))
        cl = tinytuya.Cloud(apiRegion=c['apiRegion'], apiKey=c['apiKey'], apiSecret=c['apiSecret'], apiDeviceID=c.get('apiDeviceID'))
        r = cl.cloudrequest(f"/v2.0/cloud/thing/{t_cfg['id']}/shadow/properties")
        if not r.get('success', True) or 'result' not in r:
            # es. prova di Tuya IoT Core scaduta: mostro il messaggio vero di Tuya
            problemi['termostato'] = f"il cloud Tuya risponde: {r.get('msg') or r.get('code') or r} (se e' scaduta la prova, rinnovala su platform.tuya.com)"
            return
        p = {x['code']: x['value'] for x in r['result']['properties']}
        modi_ok = t_cfg.get('modi_automatici', ['auto', 'temporary'])
        modo_ritocco = t_cfg.get('modo_ritocco', 'temporary')
        if p.get('mode') not in modi_ok:
            problemi['termostato'] = f"termostato in manuale ('{p.get('mode')}'): il programma automatico non vale"
        elif p.get('mode') == modo_ritocco:
            # ritocco a mano fino alla prossima fascia: normale, ma lo segnalo se dura troppo
            da = stato.get('temporaneo_da') or ora.isoformat()
            stato['temporaneo_da'] = da
            if ora - dt.datetime.fromisoformat(da) > dt.timedelta(hours=t_cfg.get('ritocco_max_ore', 3)):
                problemi['termostato'] = f"termostato in ritocco manuale da piu' di {t_cfg.get('ritocco_max_ore', 3)} ore"
        if p.get('mode') != modo_ritocco:
            stato.pop('temporaneo_da', None)

        # 3: caldaia che non scalda (serve il Lab con i sensori indicati)
        c_cfg = cfg.get('caldaia_non_scalda') or {}
        sensori = c_cfg.get('sensori') or []
        media = None
        if lab and sensori:
            t = [temperature(lab).get(i) for i in sensori]
            t = [x for x in t if isinstance(x, (int, float))]
            media = sum(t) / len(t) if t else None
        caldo = stato.get('caldo')
        if p.get('work_state') == 'heating' and media is not None:
            if not caldo:
                stato['caldo'] = {'da': ora.isoformat(timespec='minutes'), 'media': round(media, 2)}
            elif ora - dt.datetime.fromisoformat(caldo['da']) >= dt.timedelta(minutes=c_cfg.get('dopo_minuti', 45)):
                if media - caldo['media'] < c_cfg.get('aumento_minimo', 0.2):
                    problemi['caldaia'] = (f"possibile caldaia ferma: il termostato chiede caldo dalle {caldo['da'][11:]} ma "
                                           f"i sensori sono passati da {caldo['media']:.1f} a {media:.1f} °C: "
                                           f"controlla display, pressione e gas")
                else:
                    stato['caldo'] = {'da': ora.isoformat(timespec='minutes'), 'media': round(media, 2)}
        else:
            stato.pop('caldo', None)
    except Exception as e:
        problemi['termostato'] = f'termostato non leggibile dal cloud ({type(e).__name__}: {str(e)[:120]})'


def controlla_attivita(cfg, problemi):
    prefisso = cfg.get('prefisso_attivita')
    if not prefisso or os.name != 'nt':
        return
    # 267011 = mai partita, 267009 = in corso, 267014 = fermata a mano
    try:
        out = ps(f"Get-ScheduledTask -TaskName '{prefisso}*' | Where-Object State -ne 'Disabled' | ForEach-Object {{ "
                 "$i = Get-ScheduledTaskInfo $_; '{0}|{1}|{2:yyyy-MM-ddTHH:mm}|{3}' -f $_.TaskName,$i.LastTaskResult,$i.LastRunTime,$_.State }")
        for riga in out.splitlines():
            if riga.count('|') < 3:
                continue
            nome, esito, quando, stato_att = riga.rsplit('|', 3)
            if esito in ('0', '267011', '267009', '267014'):
                continue
            # 2147946720 = avvio rifiutato perche' l'attivita' e' gia' in corso: non e' un guasto se sta girando
            if esito == '2147946720' and stato_att.strip() == 'Running':
                continue
            if ora - dt.datetime.fromisoformat(quando) < dt.timedelta(hours=24):
                problemi[f'attivita:{nome}'] = f"attivita' '{nome}' finita con errore {esito} alle {quando[11:]}"
    except Exception as e:
        problemi['attivita'] = f"non riesco a leggere le attivita' ({type(e).__name__})"


def controlla_registri(cfg, problemi):
    # righe ERRORE di oggi (restano avvisi fino a mezzanotte)
    for reg in cfg.get('registri') or []:
        path = percorso(reg)
        try:
            for riga in open(path, encoding='utf-8', errors='replace'):
                if 'ERRORE' in riga and riga.startswith(ora.strftime('%Y-%m-%d')):
                    problemi[f'registro:{os.path.basename(path)}:{riga[:16]}'] = f'{os.path.basename(path)}: {riga.strip()[:160]}'
        except FileNotFoundError:
            pass


def controlla_programma_caldaia(cfg, problemi):
    p_cfg = cfg.get('programma_caldaia') or {}
    f = percorso(p_cfg.get('registro'))
    if not f or not os.path.exists(f):
        return
    try:
        ultima = open(f, encoding='utf-8').read().strip().splitlines()[-1]
        quando = dt.datetime.strptime(ultima[:16], '%Y-%m-%d %H:%M')
        if ora - quando > dt.timedelta(hours=p_cfg.get('max_ore', 26)):
            problemi['caldaia-programma'] = f'programma della caldaia non aggiornato dal {quando:%d/%m %H:%M}'
        elif p_cfg.get('parola_ok') and p_cfg['parola_ok'] not in ultima:
            problemi['caldaia-programma'] = f'ultimo aggiornamento della caldaia non confermato: {ultima[17:120]}'
    except Exception:
        problemi['caldaia-programma'] = 'registro della caldaia vuoto o illeggibile'


def controlla_stanze(cfg, lab, problemi):
    if not lab:
        return
    temp = temperature(lab)
    for s in cfg.get('stanze') or []:
        t = temp.get(s.get('sensore'))
        minimo = s.get('minimo')
        if isinstance(t, (int, float)) and minimo is not None and t < minimo:
            problemi[f"freddo:{s.get('nome')}"] = f"{s.get('nome')} sotto {minimo} °C ({t} °C): controlla riscaldamento e finestre"


def controlla(cfg, stato):
    problemi = {}
    lab = leggi_lab(cfg, problemi)
    controlla_termostato(cfg, lab, stato, problemi)
    controlla_attivita(cfg, problemi)
    controlla_registri(cfg, problemi)
    controlla_programma_caldaia(cfg, problemi)
    controlla_stanze(cfg, lab, problemi)
    return problemi


def main():
    ap = argparse.ArgumentParser(description='Sentinella delle automazioni di casa (solo controlli).')
    ap.add_argument('--config', default=os.path.join(QUI, 'config.json'))
    ap.add_argument('--prova', action='store_true', help='stampa i problemi e non scrive nessun file')
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding='utf-8'))
    log = percorso(cfg.get('registro', 'sentinella.log'))
    file_stato = percorso(cfg.get('stato', 'sentinella-stato.json'))
    avvisi = percorso(cfg.get('avvisi', 'avvisi.json'))

    def scrivi(msg):
        if a.prova:
            print(msg)
            return
        with open(log, 'a', encoding='utf-8') as f:
            f.write(f'{ora:%Y-%m-%d %H:%M} {msg}\n')

    try:
        stato = json.load(open(file_stato, encoding='utf-8'))
    except Exception:
        stato = {}
    try:
        problemi = controlla(cfg, stato)
        prima = stato.get('problemi', {})
        for k, v in problemi.items():
            if k not in prima:
                scrivi(f'PROBLEMA {v}')
        for k, v in prima.items():
            if k not in problemi:
                scrivi(f'risolto: {v}')
        stato['problemi'] = problemi
        stato['controllato'] = ora.isoformat(timespec='minutes')
        if a.prova:
            print(f'prova finita: {len(problemi)} problemi, nessun file scritto')
            return
        json.dump(stato, open(file_stato, 'w', encoding='utf-8'), ensure_ascii=False)
        json.dump({'controllato': stato['controllato'], 'problemi': list(problemi.values())},
                  open(avvisi, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    except Exception as e:
        scrivi(f'ERRORE della sentinella {type(e).__name__}: {str(e)[:200]}')
        if a.prova:
            raise


if __name__ == '__main__':
    main()
