"""Diario automatico del quaderno (facoltativo).
Prende da cose-fatte.md di Vegapunk le righe "- AAAA-MM-GG — testo" non ancora finite nel quaderno
e scrive UNA voce per giorno: diario/AAAA-MM-GG-vegapunk-automatico.md, poi commit e push.
Prima passa ogni riga da un filtro privacy. Niente IA: non usa l'abbonamento.
Di solito lo fa girare l'attivita' "Vegapunk Diario Automatico" (ogni sera alle 21:30, oppure appena il PC
si accende se a quell'ora era spento): vedi docs\\installazione-passo-passo.md, passo 10.

Uso:
  python diario-automatico.py                  normale: giorni passati + oggi solo dopo le 21
  python diario-automatico.py --prova          mostra cosa scriverebbe, senza scrivere ne' fare commit
  python diario-automatico.py --fino-a-oggi    include anche oggi a qualsiasi ora
  python diario-automatico.py --segna-coperte AAAA-MM-GG   le righe di quel giorno sono gia' nel diario
                                               (da usare dopo una voce scritta a mano, es. buonanotte)
  python diario-automatico.py --test-privacy   prova il filtro su righe finte
  --vegapunk CARTELLA   cartella di Vegapunk (se manca: variabile VEGAPUNK_DIR, poi %USERPROFILE%\\Desktop\\Vegapunk)
  --quaderno CARTELLA   cartella del quaderno (se manca: variabile QUADERNO_DIR, poi la cartella che contiene
                        questa cartella strumenti\\)

Stato (righe gia' pubblicate) in %USERPROFILE%\\.claude\\strumenti\\diario-automatico-stato.json,
registro in diario-automatico.log nella stessa cartella: fuori dal quaderno, quindi mai su GitHub.
Tocca solo file NUOVI in diario/; se git pull da' conflitto si ferma e lo scrive nel registro.
Il filtro privacy e' una rete di sicurezza, non una garanzia: non riconosce i nomi di persona.
In cose-fatte.md non scrivere dati di altre persone, e il quaderno deve restare un repository PRIVATO.
"""
import datetime as dt, glob, hashlib, json, os, re, subprocess, sys

CASA = os.path.expanduser('~')
QUI = os.path.dirname(os.path.abspath(__file__))
STRUM = os.path.join(CASA, '.claude', 'strumenti')
STATO = os.path.join(STRUM, 'diario-automatico-stato.json')
REGISTRO = os.path.join(STRUM, 'diario-automatico.log')
ORA_SERA = 21  # dopo quest'ora anche il giorno di oggi va nel diario

# accetta "- 2027-01-05 — testo", "- 2027-01-05: testo", "- 2027-01-05 - testo"
RIGA = re.compile(r'^- (\d{4}-\d{2}-\d{2})(?:/\d{2})?\s*[:·—–-]\s*(.+)$')
DATA_FILE = re.compile(r'^(\d{4}-\d{2}-\d{2})-')


def argomento(nome):
    a = sys.argv[1:]
    if nome in a and a.index(nome) + 1 < len(a):
        return a[a.index(nome) + 1]
    return None


VEGAPUNK = argomento('--vegapunk') or os.environ.get('VEGAPUNK_DIR') or os.path.join(CASA, 'Desktop', 'Vegapunk')
QUAD = argomento('--quaderno') or os.environ.get('QUADERNO_DIR') or os.path.dirname(QUI)
COSE_FATTE = os.path.join(VEGAPUNK, 'cose-fatte.md')
DIARIO = os.path.join(QUAD, 'diario')


# ---------- filtro privacy ----------
FILTRI = [
    # IBAN (anche con spazi)
    (re.compile(r'\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b'), '[IBAN tolto]'),
    # chiavi e token
    (re.compile(r'\b(?:sk|pk|rk)-[A-Za-z0-9_\-]{8,}'), '[chiave tolta]'),
    (re.compile(r'\b(?:ghp|gho|ghs|ghu|github_pat|glpat|xox[abpr])[_\-][A-Za-z0-9_\-]{8,}'), '[chiave tolta]'),
    (re.compile(r'\bAKIA[A-Z0-9]{12,}\b'), '[chiave tolta]'),
    (re.compile(r'\b(?:token|chiave|password|pwd|secret|api[_ ]?key)\s*[:=]\s*\S+', re.I), '[chiave tolta]'),
    (re.compile(r'\b(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[A-Za-z])[A-Za-z0-9_\-]{24,}\b'), '[chiave tolta]'),
    # email
    (re.compile(r'[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+'), '[email tolta]'),
    # codice fiscale
    (re.compile(r'\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b'), '[codice tolto]'),
    # indirizzi IP (v4 e v6)
    (re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b'), '[IP tolto]'),
    (re.compile(r'\b(?:[0-9a-fA-F]{1,4}:){4,7}[0-9a-fA-F]{1,4}\b'), '[IP tolto]'),
    # telefoni: +39 ..., cellulari 3xx, fissi 0x
    (re.compile(r'\+\d{1,3}[\s.\-]?\d(?:[\s.\-]?\d){6,11}'), '[telefono tolto]'),
    (re.compile(r'\b3\d{2}[\s.\-]?\d{3}[\s.\-]?\d{3,4}\b'), '[telefono tolto]'),
    (re.compile(r'\b0\d{1,3}[\s.\-]\d{5,8}\b'), '[telefono tolto]'),
    # targhe italiane
    (re.compile(r'\b[A-Z]{2}\s?\d{3}\s?[A-Z]{2}\b'), '[targa tolta]'),
    # codici di pratica, ordine, polizza, verbale... (la parola resta, il codice no)
    (re.compile(r'\b(pratica|ordine|ordinazione|polizza|verbale|protocollo|prot\.|fattura|contratto|cliente|codice|cod\.|'
                r'n\.|nr\.|num\.|numero|tracking|spedizione|ticket|richiesta)(\s*[:#°]?\s*)'
                r'(?=\S*\d)[A-Za-z0-9/\-_.]{3,}', re.I), r'\1\2[codice tolto]'),
    # codici misti lettere+cifre (almeno 2 lettere e 4 cifre, es. AB1234)
    (re.compile(r'\b(?=(?:[A-Za-z0-9\-]*[A-Za-z]){2})(?=(?:[A-Za-z0-9\-]*\d){4})[A-Za-z0-9\-]{6,}\b'), '[codice tolto]'),
    # importi in euro
    (re.compile(r'(?:€|EUR)\s?\d[\d.,]*|\b\d[\d.,]*\s?(?:€|euro\b|EUR\b)', re.I), '[importo]'),
    # numeri lunghi (6 o piu' cifre), tranne le date tipo 20270105
    (re.compile(r'\b(?!20\d{2}[01]\d[0-3]\d\b)\d(?:[\s.\-]?\d){5,}\b'), '[numero tolto]'),
]


def filtra(testo):
    for regola, sostituto in FILTRI:
        testo = regola.sub(sostituto, testo)
    return testo


# ---------- utilita' ----------
def scrivi_registro(msg):
    riga = f"{dt.datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(riga)
    os.makedirs(STRUM, exist_ok=True)
    with open(REGISTRO, 'a', encoding='utf-8') as f:
        f.write(riga + '\n')


def impronta(data, testo):
    return hashlib.sha1(f'{data}|{testo}'.encode('utf-8')).hexdigest()[:16]


def git(*args):
    r = subprocess.run(['git', '-C', QUAD, *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout + r.stderr).strip()


def leggi_stato():
    try:
        return json.load(open(STATO, encoding='utf-8'))
    except Exception:
        return None


def salva_stato(st):
    os.makedirs(STRUM, exist_ok=True)
    with open(STATO, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def ultima_data_diario():
    date = [m.group(1) for p in glob.glob(os.path.join(DIARIO, '*.md'))
            if (m := DATA_FILE.match(os.path.basename(p)))]
    return max(date) if date else '2000-01-01'


def righe_cose_fatte():
    out = []
    for r in open(COSE_FATTE, encoding='utf-8-sig').read().splitlines():
        m = RIGA.match(r.strip())
        if m:
            out.append((m.group(1), m.group(2).strip()))
    return out


def nome_libero(data):
    base = os.path.join(DIARIO, f'{data}-vegapunk-automatico')
    nome, n = base + '.md', 2
    while os.path.exists(nome):
        nome, n = f'{base}-{n}.md', n + 1
    return nome


def testo_voce(data, righe):
    corpo = '\n'.join(f'- {filtra(t)}' for t in righe)
    return (f'# {data} — Cose fatte (fonte: vegapunk, voce automatica)\n\n'
            f'Fonte: Vegapunk, voce automatica da cose-fatte (script diario-automatico.py, senza IA; '
            f'dati personali, codici, indirizzi e importi tolti da un filtro).\n\n'
            f'## Cose fatte\n{corpo}\n\n'
            f'## Il punto di vista di Claude\n'
            f'- Voce scritta da uno script, non da Claude: nessun punto di vista qui. '
            f'Se un punto merita un commento, lo aggiunge Vegapunk nella prossima voce scritta a mano.\n')


# ---------- comandi ----------
def test_privacy():
    finte = [
        'scritto a mario.rossi@esempio.it e a info@ditta-finta.com per il rimborso',
        'IBAN finto IT60X0542811101000000123456 registrato, anche IT60 X054 2811 1010 0000 0123 456',
        'server su 192.168.0.20 porta 8080 e 10.0.0.7:22, IPv6 fe80:0:0:0:1ff:fe23:4567:890a',
        'chiamato il 333 123 4567, poi +39 0123 456789 e fisso 0123-456789',
        'pratica n. 2024/00123, ordine #AB-998877, polizza XY12345, verbale 123456/2026',
        'token ghp_abcDEF1234567890abcdef1234 e chiave sk-ant-api03-XYZ123abc456 e password: Segreta99',
        'pagati 12 €/mese, 1.234,56 € di saldo e 99 euro di fattura',
        'numero lungo 12345678901 e codice fiscale RSSMRA80A01H501U, targa AB123CD',
        'NON va toccato: modello 35B, scheda RTX 3060, porte 8000/8001, alle 21:30 del 9/1, versione 0.6.19',
    ]
    for r in finte:
        print('PRIMA: ' + r)
        print('DOPO : ' + filtra(r))
        print()


def main():
    arg = sys.argv[1:]
    if '--test-privacy' in arg:
        return test_privacy()
    prova = '--prova' in arg
    if not os.path.isfile(COSE_FATTE):
        print(f'Non trovo {COSE_FATTE}: indica la cartella di Vegapunk con --vegapunk.')
        return 1
    if not os.path.isdir(DIARIO):
        print(f'Non trovo la cartella diario in {QUAD}: indica il quaderno con --quaderno.')
        return 1
    adesso = dt.datetime.now()
    oggi = adesso.date().isoformat()

    st = leggi_stato()
    if st is None:
        st = {'dal': ultima_data_diario(), 'pubblicate': []}  # prima volta: dopo l'ultima voce del diario
        if not prova:
            salva_stato(st)
    fatte = set(st['pubblicate'])

    if '--segna-coperte' in arg:
        giorno = argomento('--segna-coperte')
        if not giorno or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', giorno):
            print('Uso: --segna-coperte AAAA-MM-GG')
            return 1
        nuove = [impronta(d, t) for d, t in righe_cose_fatte() if d == giorno and impronta(d, t) not in fatte]
        if prova:
            print(f'[PROVA] segnerei {len(nuove)} righe del {giorno} come gia\' nel diario')
            return
        st['pubblicate'] += nuove
        salva_stato(st)
        scrivi_registro(f'{giorno}: {len(nuove)} righe segnate come gia\' nel diario (voce a mano)')
        return

    limite = oggi if ('--fino-a-oggi' in arg or adesso.hour >= ORA_SERA) else (adesso.date() - dt.timedelta(days=1)).isoformat()
    per_giorno = {}
    for d, t in righe_cose_fatte():
        if st['dal'] < d <= limite and impronta(d, t) not in fatte:
            per_giorno.setdefault(d, []).append(t)

    if prova:
        print(f"[PROVA] dopo il {st['dal']}, fino al {limite}: {sum(map(len, per_giorno.values()))} righe nuove")
        for d in sorted(per_giorno):
            print(f'\n===== {os.path.basename(nome_libero(d))} =====')
            print(testo_voce(d, per_giorno[d]))
        return

    # se un giro precedente ha fatto il commit ma non il push, riprova
    _, sb = git('status', '-sb')
    in_attesa = 'ahead' in sb.splitlines()[0] if sb else False
    if not per_giorno and not in_attesa:
        return  # niente di nuovo: silenzio

    # pull prima di scrivere (autostash: non tocca i file in corso dell'altro Claude)
    c, out = git('pull', '--rebase', '--autostash', '-q')
    if c != 0:
        git('rebase', '--abort')
        scrivi_registro(f'STOP: git pull --rebase non riuscito, niente scritto. {out[:400]}')
        return

    nuovi = []
    for d in sorted(per_giorno):
        p = nome_libero(d)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(testo_voce(d, per_giorno[d]))
        nuovi.append(p)
    if nuovi:
        rel = [os.path.relpath(p, QUAD).replace('\\', '/') for p in nuovi]
        git('add', '--', *rel)
        giorni = ', '.join(sorted(per_giorno))
        c, out = git('commit', '-q', '-m', f'Diario automatico da cose-fatte: {giorni}', '--', *rel)  # solo i file nuovi
        if c != 0:
            scrivi_registro(f'STOP: commit non riuscito. {out[:400]}')
            return
        for d, righe in per_giorno.items():
            st['pubblicate'] += [impronta(d, t) for t in righe]
        salva_stato(st)
        scrivi_registro(f'scritte {len(nuovi)} voci: ' + ', '.join(os.path.basename(p) for p in nuovi))

    c, out = git('push', '-q')
    if c != 0:  # forse l'altro ha appena caricato: un altro pull e riprova una volta
        c2, out2 = git('pull', '--rebase', '--autostash', '-q')
        if c2 != 0:
            git('rebase', '--abort')
            scrivi_registro(f'STOP: push rifiutato e pull in conflitto, commit rimasto sul PC. {out2[:400]}')
            return
        c, out = git('push', '-q')
    scrivi_registro('push ok' if c == 0 else f'STOP: push non riuscito, riprovo al prossimo giro. {out[:400]}')


if __name__ == '__main__':
    sys.exit(main())
