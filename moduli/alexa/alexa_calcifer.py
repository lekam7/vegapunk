"""Skill Alexa privata per Calcifer. Gira sul server di casa, porta locale (predefinita 8790).
Alexa -> Tailscale Funnel (pubblico, solo /alexa) -> questo programma -> risposte veloci dai dati o Calcifer (claude -p).

Sicurezza: la libreria ufficiale di Amazon verifica firma e data di ogni richiesta; accetto solo il mio skill_id
(file alexa-config.json, che resta solo sul server). Calcifer qui puo' solo LEGGERE (agenda ed eventuale salute):
niente comandi, niente modifiche. I comandi di casa passano da casa_alexa.py, con un elenco chiuso.
Alexa aspetta al massimo ~8 s: se Calcifer non ha finito in 6 s, la risposta resta pronta per
"Alexa, chiedi al mio assistente la risposta" (una sola risposta in sospeso per tutti: pensato per una persona sola).

Impostazioni in config.json (copia di config.example.json), chiave della skill in alexa-config.json.
"""
import datetime as dt, json, os, re, subprocess, sys, threading
from flask import Flask
from ask_sdk_core.skill_builder import CustomSkillBuilder
from ask_sdk_core.api_client import DefaultApiClient
from ask_sdk_model.ui import AskForPermissionsConsentCard
from ask_sdk_core.utils import is_intent_name, is_request_type
from flask_ask_sdk.skill_adapter import SkillAdapter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_alexa  # noqa: E402  (solo per leggere le impostazioni di casa; i comandi girano in un processo a parte)

CONFIG = json.load(open(os.path.join(QUI, 'alexa-config.json'), encoding='utf-8'))
IMP = casa_alexa.carica_impostazioni()
NOME = IMP.get('nome_utente') or ''
AGENDA = casa_alexa.percorso(IMP.get('agenda'))
# Dati del bracciale (facoltativi): se il file non e' indicato o non esiste, niente risposte su sonno, battito e passi.
SALUTE = casa_alexa.percorso(IMP.get('salute'))
CON_SALUTE = bool(SALUTE and os.path.exists(SALUTE))
LOG = os.path.join(QUI, 'alexa.log')
CLAUDE = casa_alexa.percorso(IMP.get('claude')) or os.path.join(os.path.expanduser('~'), '.local', 'bin', 'claude.exe')
PYTHON_CASA = casa_alexa.percorso(IMP.get('python_casa')) or sys.executable   # quello con tinytuya / connectlife
ATTESA = 6.0
pronta = {'domanda': None, 'risposta': None, 'in_corso': False}


def scrivi(m):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'{dt.datetime.now():%Y-%m-%d %H:%M:%S} {m}\n')


def leggi(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return {}


def ore(m):
    return f'{m // 60} ore e {m % 60} minuti' if m else None


# ---------------------------------------------------------------- risposte veloci (senza Calcifer)
def r_sonno():
    o = leggi(SALUTE).get('oggi', {})
    n = o.get('sonno')
    if not n:
        return 'Il bracciale non ha ancora registrato la notte. Prova più tardi, dopo che il telefono si è sincronizzato.'
    t = f"Hai dormito {ore(n['dormito_min'])}, dalle {n['inizio']} alle {n['fine']}."
    if o.get('punteggio_sonno') is not None:
        t += f" Punteggio del sonno {o['punteggio_sonno']}."
    if o.get('prontezza') is not None:
        t += f" Prontezza {o['prontezza']}."
    return t


GIORNI_SETT = ['luned', 'marted', 'mercoled', 'gioved', 'venerd', 'sabato', 'domenica']
NOMI_SETT = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']


def giorno_chiesto(frase, oggi):
    """Il giorno nominato nella frase (oggi, domani, dopodomani, lunedì..domenica, "il 12"); None se non c'è."""
    f = (frase or '').lower()
    if 'dopodomani' in f:
        return oggi + dt.timedelta(days=2)
    if 'domani' in f:
        return oggi + dt.timedelta(days=1)
    if re.search(r'(?<![a-z])(oggi|stasera|stanotte|stamattina|stamani)(?![a-z])', f):
        return oggi
    for i, g in enumerate(GIORNI_SETT):  # un giorno uguale a oggi vale oggi ("domenica" detto di domenica)
        if g in f:
            return oggi + dt.timedelta(days=(i - oggi.weekday()) % 7)
    m = re.search(r'(?:il|del|al|per)\s+(\d{1,2})(?!\d)', f)
    if m and 1 <= int(m.group(1)) <= 31:
        n = int(m.group(1))
        y, mo = oggi.year, oggi.month
        if n < oggi.day:  # giorno già passato: il mese prossimo
            y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
        try:
            return dt.date(y, mo, n)
        except ValueError:
            return None
    return None


def r_turno(frase=''):
    ev = leggi(AGENDA).get('eventi', [])
    oggi = dt.date.today()
    g = giorno_chiesto(frase, oggi)
    if g:
        diff = (g - oggi).days
        nome = {0: 'oggi', 1: 'domani'}.get(diff) or f'{NOMI_SETT[g.weekday()]} {g.day}'
        di = [e['titolo'] for e in ev if e.get('data') == g.isoformat() and re.match(r'(?i)(turno|riposo)', e.get('titolo', ''))]
        if not di:
            return f'Per {nome} non ho il turno in agenda.'
        return f'{nome[0].upper() + nome[1:]}: ' + ', '.join(t.lower().replace('turno', 'turno alle') for t in di) + '.'

    # "quando sono di riposo" -> elenca i prossimi giorni di riposo
    if re.search(r'(?i)ripos|liber', frase):
        rip = sorted(e['data'] for e in ev if e.get('data') and e['data'] >= oggi.isoformat()
                     and re.match(r'(?i)riposo', e.get('titolo', '')))[:3]
        if not rip:
            return 'Nei turni che ho in agenda non trovo giorni di riposo.'
        nomi_r = []
        for d in rip:
            gg = dt.date.fromisoformat(d); diff = (gg - oggi).days
            nomi_r.append({0: 'oggi', 1: 'domani'}.get(diff) or f'{NOMI_SETT[gg.weekday()]} {gg.day}')
        return 'Sei di riposo ' + (nomi_r[0] if len(nomi_r) == 1 else ', '.join(nomi_r[:-1]) + ' e ' + nomi_r[-1]) + '.'

    prossimi = sorted((e['data'], e['titolo']) for e in ev if e.get('data') and e['data'] >= oggi.isoformat()
                      and re.match(r'(?i)(turno|riposo)', e.get('titolo', '')))[:2]
    if not prossimi:
        return 'Non trovo turni in agenda.'
    nomi = {0: 'oggi', 1: 'domani'}
    parti = []
    for d, t in prossimi:
        diff = (dt.date.fromisoformat(d) - oggi).days
        quando = nomi.get(diff) or dt.date.fromisoformat(d).strftime('%d/%m')
        parti.append(f'{quando} {t.lower().replace("turno", "turno alle")}')
    return 'Allora: ' + ', '.join(parti) + '.'


def r_passi():
    o = leggi(SALUTE).get('oggi', {})
    return f"Oggi hai fatto {o['steps']} passi." if o.get('steps') else 'Non ho ancora i passi di oggi.'


def r_cuore():
    o = leggi(SALUTE).get('oggi', {}); b = leggi(SALUTE).get('base', {})
    parti = []
    if o.get('resting_hr'):
        parti.append(f"battito a riposo {o['resting_hr']}" + (f", la tua media è {round(b['battito_riposo'])}" if b.get('battito_riposo') else ''))
    if o.get('hr_avg'):
        parti.append(f"oggi in media {o['hr_avg']}, minimo {o.get('hr_min')} e massimo {o.get('hr_max')}")
    if o.get('hrv_ms'):
        parti.append(f"variabilità {o['hrv_ms']} millisecondi")
    return ('Il tuo cuore: ' + '; '.join(parti) + '.') if parti else 'Non ho ancora i dati del battito di oggi: aspetta che il telefono sincronizzi il bracciale.'


# "turno" prima di tutto: "che turno ho stanotte" contiene "notte" e non deve finire nel sonno
VELOCI = [(r'turno', r_turno)]
if CON_SALUTE:
    VELOCI += [(r'battit|cuore|pulsazion|frequenza', r_cuore), (r'dormit|sonno|notte', r_sonno)]
VELOCI += [(r'turno|lavor|riposo', r_turno)]
if CON_SALUTE:
    VELOCI += [(r'passi|cammin', r_passi)]


# ---------------------------------------------------------------- Calcifer
def chiedi_calcifer(domanda):
    a_chi = f'a {NOME} ' if NOME else ''
    fonti = f'{AGENDA} (turni e impegni)' + (f' e {SALUTE} (dati del bracciale)' if CON_SALUTE else '')
    prompt = (f'Sei Calcifer, rispondi {a_chi}che ti parla da Alexa: massimo 3 frasi brevi in italiano, da leggere ad alta voce, '
              f'niente elenchi, simboli o markdown. Se servono dati, leggi solo questi file: {fonti}. Domanda: {domanda}')
    cartelle = [os.path.dirname(AGENDA)] + ([os.path.dirname(SALUTE)] if CON_SALUTE else [])
    cmd = [CLAUDE, '-p', prompt, '--allowedTools', 'Read']
    for c in cartelle:
        cmd += ['--add-dir', c]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', timeout=120, stdin=subprocess.DEVNULL)
        testo = re.sub(r'[*#_`>|]', '', r.stdout).strip() or 'Non sono riuscito a rispondere.'
    except Exception as e:
        testo = 'Ho avuto un problema a rispondere.'
        scrivi(f'ERRORE claude: {e}')
    pronta.update(risposta=testo[:900], in_corso=False)
    scrivi(f'risposta: {testo[:200]}')


PAROLE_CASA = casa_alexa.parole_casa(IMP)


def comando_casa(frase):
    """Luci e condizionatori (elenco chiuso in casa_alexa.py). None se non e' un comando di casa."""
    if not re.search(PAROLE_CASA, frase.lower()):
        return None
    esito = {}

    def vai():
        try:
            r = subprocess.run([PYTHON_CASA, os.path.join(QUI, 'casa_alexa.py'), frase], capture_output=True,
                               text=True, encoding='utf-8', timeout=60, stdin=subprocess.DEVNULL)
            esito['t'] = r.stdout.strip() if r.returncode == 0 else (None if r.returncode == 3 else 'Il comando non è riuscito.')
            if r.returncode not in (0, 3):
                scrivi(f'ERRORE casa: {(r.stdout + r.stderr)[-300:]}')
            registro_casa(f'"{frase}" -> esito {r.returncode}: ' + ((r.stdout + r.stderr).strip()[-200:] or 'nessun testo'))
        except subprocess.TimeoutExpired:
            esito['t'] = 'Il comando non è riuscito.'
            registro_casa(f'"{frase}" -> TEMPO SCADUTO (60 s), nessuna risposta dal comando')
        except Exception as e:
            esito['t'] = 'Il comando non è riuscito.'
            scrivi(f'ERRORE casa: {e}')
            registro_casa(f'"{frase}" -> ERRORE {type(e).__name__}: {str(e)[:150]}')
    th = threading.Thread(target=vai, daemon=True)
    th.start(); th.join(ATTESA)
    if th.is_alive():
        registro_casa(f'"{frase}" -> lento: risposto ad Alexa "ci sto lavorando", esito in arrivo')
        return 'Ci sto lavorando, il dispositivo risponde lento: tra poco è fatto.'
    return esito.get('t')


def registro_casa(m):
    """Ogni comando di casa lascia SEMPRE una riga in alexa-casa.log (esito, errore o tempo scaduto)."""
    try:
        with open(os.path.join(QUI, 'alexa-casa.log'), 'a', encoding='utf-8') as f:
            f.write(f'{dt.datetime.now():%Y-%m-%d %H:%M:%S} [alexa] {m}\n')
    except Exception:
        pass


def rispondi(domanda):
    d = (domanda or '').lower()
    casa = comando_casa(d)
    if casa:
        return casa
    for regola, f in VELOCI:
        if re.search(regola, d) and len(d.split()) <= 8:
            return f(d) if f is r_turno else f()
    pronta.update(domanda=domanda, risposta=None, in_corso=True)
    th = threading.Thread(target=chiedi_calcifer, args=(domanda,), daemon=True)
    th.start(); th.join(ATTESA)
    if pronta['risposta']:
        return pronta['risposta']
    return 'Ci sto pensando. Tra qualche secondo dimmi: Alexa, chiedi al mio assistente la risposta.'


# ---------------------------------------------------------------- sveglie (promemoria Alexa)
PERMESSO = 'alexa::alerts:reminders:skill:readwrite'
PREFISSO = 'Sveglia!'
SVEGLIE = IMP.get('sveglie') or {}


def ora_sveglia(inizio):
    """Ora della sveglia per un turno che inizia a 'inizio' (HH:MM), secondo le regole in config.json:
    vale la prima regola con inizio del turno prima di 'turno_prima_delle'. Nessuna regola adatta: niente sveglia."""
    h, m = map(int, inizio.split(':'))
    for r in SVEGLIE.get('regole', []):
        hh, mm = map(int, r['turno_prima_delle'].split(':'))
        if h * 60 + m < hh * 60 + mm:
            return r['sveglia']
    return None


def sveglie_da_mettere():
    ev = leggi(AGENDA).get('eventi', [])
    adesso = dt.datetime.now()
    fine = (adesso + dt.timedelta(days=SVEGLIE.get('giorni', 7))).date().isoformat()
    out = []
    for e in ev:
        mt = re.match(r'(?i)turno (\d{1,2}:\d{2})', e.get('titolo', ''))
        if not mt or not e.get('data') or e['data'] > fine:
            continue
        sv = ora_sveglia(mt.group(1))
        if not sv:
            continue
        quando = dt.datetime.fromisoformat(f"{e['data']}T{sv}")
        if quando > adesso + dt.timedelta(minutes=5):
            out.append((quando, mt.group(1)))
    return sorted(out)


def metti_sveglie(h):
    from ask_sdk_model.services.reminder_management import (ReminderRequest, Trigger, TriggerType, AlertInfo,
        SpokenInfo, SpokenText, PushNotification, PushNotificationStatus)
    perm = h.request_envelope.context.system.user.permissions
    if not (perm and perm.consent_token):
        return None
    srv = h.service_client_factory.get_reminder_management_service()
    tolte = 0
    for r in (srv.get_reminders().alerts or []):   # solo i promemoria creati da questa skill
        try:
            if PREFISSO in json.dumps(r.alert_info.to_dict() if r.alert_info else {}, ensure_ascii=False):
                srv.delete_reminder(r.alert_token); tolte += 1
        except Exception as e:
            scrivi(f'ERRORE togliendo sveglia: {e}')
    messe = []
    for quando, turno in sveglie_da_mettere():
        testo = f'{PREFISSO} Oggi turno alle {turno}.'
        req = ReminderRequest(
            request_time=dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S'),
            trigger=Trigger(object_type=TriggerType.SCHEDULED_ABSOLUTE, scheduled_time=quando.strftime('%Y-%m-%dT%H:%M:%S'),
                            time_zone_id=SVEGLIE.get('fuso_orario', 'Europe/Rome')),
            alert_info=AlertInfo(SpokenInfo([SpokenText(locale='it-IT', text=testo)])),
            push_notification=PushNotification(PushNotificationStatus.ENABLED))
        srv.create_reminder(req)
        messe.append(quando)
    scrivi(f'sveglie: tolte {tolte}, messe {[q.strftime("%d/%m %H:%M") for q in messe]}')
    if not messe:
        return f"Nei prossimi {SVEGLIE.get('giorni', 7)} giorni non trovo turni in agenda, quindi nessuna sveglia."
    elenco = ', '.join(f"{NOMI_SETT[q.weekday()]} alle {q.hour}" + (f" e {q.minute}" if q.minute else '') for q in messe)
    return f'Fatto, ho messo {len(messe)} sveglie: {elenco}. Nei giorni di riposo niente sveglia.'


# ---------------------------------------------------------------- skill
sb = CustomSkillBuilder(api_client=DefaultApiClient())
sb.skill_id = CONFIG['skill_id']


@sb.request_handler(can_handle_func=is_request_type('LaunchRequest'))
def avvio(h):
    saluto = f'Ciao {NOME}, dimmi.' if NOME else 'Ciao, dimmi.'
    return h.response_builder.speak(saluto).ask('Cosa vuoi sapere?').response


# Nelle frasi "domani {domanda}" Alexa manda solo lo slot e la parola "domani" si perde.
# Con un intento per ogni parola (modello vocale) rimetto io la parola davanti alla domanda.
QUANDO_INTENTI = {'ChiediIntent': '', 'ChiediOggiIntent': 'oggi', 'ChiediDomaniIntent': 'domani',
                  'ChiediStaseraIntent': 'stasera', 'ChiediStanotteIntent': 'stanotte'}


def domanda_completa(intento, slots):
    """La domanda con il giorno ricostruito dall'intento (o da uno slot 'quando', se un giorno ci sarà)."""
    s = (slots or {}).get('domanda')
    domanda = ((s.value if s else '') or '').strip()
    q = (slots or {}).get('quando')
    quando = ((q.value if q else '') or '').strip() or QUANDO_INTENTI.get(intento, '')
    if quando and not re.search(rf'(?<![a-z]){re.escape(quando.lower())}(?![a-z])', domanda.lower()):
        domanda = f'{quando} {domanda}'.strip()
    return domanda


@sb.request_handler(can_handle_func=lambda h: any(is_intent_name(n)(h) for n in QUANDO_INTENTI))
def chiedi(h):
    intento = h.request_envelope.request.intent
    domanda = domanda_completa(intento.name, intento.slots)
    scrivi(f'domanda: {domanda} ({intento.name})')
    return h.response_builder.speak(rispondi(domanda)).set_should_end_session(True).response


@sb.request_handler(can_handle_func=is_intent_name('SveglieIntent'))
def sveglie(h):
    try:
        t = metti_sveglie(h)
    except Exception as e:
        scrivi(f'ERRORE sveglie: {e}')
        t = 'Non sono riuscito a mettere le sveglie.'
    if t is None:
        return (h.response_builder.speak("Prima devi darmi il permesso dei promemoria: ti ho mandato la richiesta nell'app Alexa. "
                                         'Accettala e poi richiedimelo.')
                .set_card(AskForPermissionsConsentCard(permissions=[PERMESSO])).set_should_end_session(True).response)
    return h.response_builder.speak(t).set_should_end_session(True).response


VERBI = {'AccendiIntent': 'accendere', 'SpegniIntent': 'spegnere', 'ImpostaIntent': 'mettere'}


@sb.request_handler(can_handle_func=lambda h: any(is_intent_name(n)(h) for n in VERBI))
def casa(h):
    nome = h.request_envelope.request.intent.name
    slot = h.request_envelope.request.intent.slots.get('cosa')
    cosa = (slot.value if slot else '') or ''
    if 'svegli' in cosa.lower():
        return sveglie(h)
    frase = f'{VERBI[nome]} {cosa}'
    scrivi(f'casa: {frase}')
    t = comando_casa(frase) or casa_alexa.cosa_posso(IMP)
    return h.response_builder.speak(t).set_should_end_session(True).response


@sb.request_handler(can_handle_func=is_intent_name('RispostaIntent'))
def risposta(h):
    if pronta['risposta']:
        t = pronta['risposta']
    elif pronta['in_corso']:
        t = 'Non ho ancora finito, riprova tra qualche secondo.'
    else:
        t = 'Non ho risposte in sospeso.'
    return h.response_builder.speak(t).set_should_end_session(True).response


@sb.request_handler(can_handle_func=lambda h: is_intent_name('AMAZON.HelpIntent')(h))
def aiuto(h):
    esempio = 'come ho dormito, ' if CON_SALUTE else ''
    return h.response_builder.speak(f'Chiedimi per esempio: {esempio}che turno ho domani, oppure qualsiasi domanda.').ask('Dimmi.').response


@sb.request_handler(can_handle_func=lambda h: is_intent_name('AMAZON.CancelIntent')(h) or is_intent_name('AMAZON.StopIntent')(h)
                    or is_intent_name('AMAZON.FallbackIntent')(h) or is_request_type('SessionEndedRequest')(h))
def fine(h):
    return h.response_builder.speak('Va bene.').set_should_end_session(True).response


@sb.exception_handler(can_handle_func=lambda h, e: True)
def errore(h, e):
    scrivi(f'ERRORE: {e}')
    return h.response_builder.speak('Scusa, qualcosa non ha funzionato.').response


app = Flask(__name__)


@app.before_request
def registra_arrivo():
    from flask import request
    try:
        r = (request.get_json(silent=True) or {}).get('request', {})
        scrivi(f"arrivata: {r.get('type')} {r.get('intent', {}).get('name', '')} lingua={r.get('locale')}")
    except Exception:
        pass


# SkillAdapter controlla firma, data e skill_id di ogni richiesta: le richieste false vengono rifiutate.
SkillAdapter(skill=sb.create(), skill_id=CONFIG['skill_id'], app=app).register(app=app, route='/alexa')

if __name__ == '__main__':
    from waitress import serve
    # solo 127.0.0.1: da fuori si arriva soltanto attraverso Tailscale Funnel su /alexa
    serve(app, host='127.0.0.1', port=int(IMP.get('porta', 8790)))
