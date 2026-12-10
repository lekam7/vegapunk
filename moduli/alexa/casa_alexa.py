"""Comandi di casa da Alexa ("Alexa, chiedi al mio assistente di spegnere le luci").
Gira sul server con il Python che ha le librerie dei dispositivi. Uso: python casa_alexa.py "<frase>"
Stampa una riga da far dire ad Alexa. Esce con 3 se la frase non e' un comando di casa.

Cosa puo' fare (elenco chiuso, niente altro), secondo la sezione "casa" di config.json:
  luci: accendi / spegni / luminosita' N%         con un tuo script (vedi README, "Luci")
  condizionatori: accendi (caldo) / spegni / temperatura   con clima.py del pacchetto termostato-turni (ConnectLife)
Gli apparecchi in "da_non_toccare" (per esempio la presa del PC o la caldaia) non vengono MAI comandati:
il controllo e' fatto per primo, prima di tutto il resto. Registro in alexa-casa.log.
"""
import asyncio, contextlib, datetime as dt, importlib.util, io, json, os, re, subprocess, sys

QUI = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(QUI, 'alexa-casa.log')
NUMERI = {'sedici': 16, 'diciassette': 17, 'diciotto': 18, 'diciannove': 19, 'venti': 20, 'ventuno': 21,
          'ventidue': 22, 'ventitré': 23, 'ventitre': 23, 'ventiquattro': 24, 'venticinque': 25, 'ventisei': 26,
          'ventisette': 27, 'ventotto': 28, 'ventinove': 29, 'trenta': 30}
PAROLE_LUCI = r'luc[ei](?![a-z])|lampad'
PAROLE_CLIMA = r'condizionat|clima|climatizzat|aria condizionata|split'


def percorso(p):
    """%USERPROFILE% e ~ espansi; i percorsi relativi partono da questa cartella. None se vuoto."""
    if not p:
        return None
    p = os.path.expanduser(os.path.expandvars(p))
    return p if os.path.isabs(p) else os.path.join(QUI, p)


def carica_impostazioni():
    return json.load(open(os.path.join(QUI, 'config.json'), encoding='utf-8'))


def _casa(imp):
    return imp.get('casa') or {}


def parole_casa(imp):
    """Espressione con tutte le parole che fanno passare una frase da questo programma (anche quelle da rifiutare)."""
    extra = [re.escape(p.lower()) for v in _casa(imp).get('da_non_toccare', []) for p in v.get('parole', [])]
    return '|'.join([PAROLE_LUCI, PAROLE_CLIMA] + [rf'(?<![a-z]){p}(?![a-z])' for p in extra])


def cosa_posso(imp):
    c = _casa(imp)
    parti = []
    if (c.get('luci') or {}).get('script'):
        parti.append(c['luci'].get('nome', 'le luci'))
    if c.get('condizionatori'):
        parti.append('i condizionatori: ' + ' e '.join(v['nome'] for v in c['condizionatori'].values()))
    if not parti:
        return 'Da qui non comando nessun apparecchio di casa.'
    return 'Da qui posso comandare ' + ' e '.join(parti) + '.'


def scrivi(m):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'{dt.datetime.now():%Y-%m-%d %H:%M:%S} {m}\n')


def numero(t):
    m = re.search(r'\b(\d{1,3})\b', t)
    if m:
        return int(m.group(1))
    for parola, n in sorted(NUMERI.items(), key=lambda x: -len(x[0])):
        if re.search(rf'\b{parola}\b', t):
            return n
    return None


def luci(cfg, azione, valore=None):
    """Lancia lo script delle luci: <script> <argomenti_prima...> accendi|spegni|luminosita [N]. Riuscito se stampa 'ok'."""
    cmd = [sys.executable, percorso(cfg['script'])] + list(cfg.get('argomenti_prima', [])) + [azione] + ([str(valore)] if valore else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    ok = r.returncode == 0 and 'ok' in r.stdout
    scrivi(f'luci {azione} {valore or ""}: {"ok" if ok else "ERRORE " + (r.stdout + r.stderr)[-200:]}')
    return ok


def carica_clima(modulo):
    """Carica clima.py FUORI da asyncio: il suo codice di avvio usa asyncio.run()."""
    argv, sys.argv = sys.argv, ['clima.py']
    spec = importlib.util.spec_from_file_location('clima', modulo)
    mod = importlib.util.module_from_spec(spec)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(mod)
    finally:
        sys.argv = argv
    return mod


async def _clima(mod, ids, props):
    api = mod.carica()
    fatti = 0
    for a in await api.get_appliances():
        if a.puid in ids:
            await api.update_appliance(a.puid, props)
            fatti += 1
    mod.salva(api)
    scrivi(f'clima {sorted(ids)} {props}: {fatti} comandati')
    return fatti == len(ids)


def clima(c, stanze, props):
    mod = carica_clima(percorso(c['clima_modulo']))
    ids = {c['condizionatori'][s]['id'] for s in stanze}
    return asyncio.run(_clima(mod, ids, props))


def esegui(frase, imp):
    c = _casa(imp)
    t = frase.lower()

    # prima di tutto: gli apparecchi da non toccare mai
    for v in c.get('da_non_toccare', []):
        if any(re.search(rf'(?<![a-z]){re.escape(p.lower())}(?![a-z])', t) for p in v.get('parole', [])):
            return v.get('risposta') or 'Questo apparecchio da qui non lo tocco.'

    accendi = re.search(r'accend|attiv', t)
    spegni = re.search(r'spegn|spent|disattiv|chiud', t)
    n = numero(t)

    if re.search(PAROLE_LUCI, t):
        lc = c.get('luci') or {}
        if not lc.get('script'):
            return 'Le luci non sono collegate a questo assistente.'
        if re.search(r'luminos|%|percento|per cento', t) and n:
            n = max(10, min(100, n))
            return f'Luci al {n} per cento.' if luci(lc, 'luminosita', n) else 'Non sono riuscito a comandare le luci.'
        if spegni:
            return 'Luci spente.' if luci(lc, 'spegni') else 'Non sono riuscito a spegnere le luci.'
        if accendi:
            return 'Luci accese.' if luci(lc, 'accendi') else 'Non sono riuscito ad accendere le luci.'
        return 'Sulle luci posso accendere, spegnere o cambiare la luminosità.'

    if re.search(PAROLE_CLIMA, t):
        cond = c.get('condizionatori') or {}
        if not cond or not c.get('clima_modulo'):
            return 'I condizionatori non sono collegati a questo assistente.'
        if re.search(r'tutt', t):
            stanze = list(cond)
        else:
            stanze = [k for k, v in cond.items() if any(p.lower() in t for p in v.get('parole', []))]
            if not stanze:
                pred = c.get('condizionatore_predefinito')
                if pred not in cond:
                    return 'Dimmi quale condizionatore: ' + ', '.join(v['nome'] for v in cond.values()) + '.'
                stanze = [pred]
        nomi = ' e '.join(cond[s]['nome'] for s in stanze)
        tmin, tmax = c.get('temperatura_min', 16), c.get('temperatura_max', 30)
        if spegni:
            props, frase_ok = {'t_power': '0'}, f'Spento il condizionatore: {nomi}.'
        elif n is not None or accendi:
            props = {'t_power': '1', 't_work_mode': str(c.get('modo_caldo', '1'))}
            if n is not None:
                if not tmin <= n <= tmax:
                    return f'La temperatura deve essere tra {tmin} e {tmax} gradi.'
                props['t_temp'] = str(n)
            frase_ok = f'Acceso il condizionatore in caldo: {nomi}' + (f', a {n} gradi.' if n else '.')
        else:
            return 'Sul condizionatore posso accenderlo, spegnerlo o mettere la temperatura.'
        try:
            ok = clima(c, stanze, props)
        except SystemExit as e:
            scrivi(f'ERRORE clima: {e}')
            return 'Il collegamento ai condizionatori è scaduto: va rifatto dal computer.'
        except Exception as e:
            scrivi(f'ERRORE clima: {type(e).__name__}: {e}')
            ok = False
        return frase_ok if ok else 'Non sono riuscito a comandare il condizionatore.'

    return None


if __name__ == '__main__':
    frase = ' '.join(sys.argv[1:])
    r = esegui(frase, carica_impostazioni())
    if r is None:
        sys.exit(3)
    scrivi(f'"{frase}" -> {r}')
    print(r)
