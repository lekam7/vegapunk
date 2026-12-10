# Guida: Calcifer legge i dati del bracciale Fitbit (Google Health)

**Solo una guida, nessun codice.** Questo pacchetto non contiene programmi per il bracciale: si usa un server MCP
scritto da altri, che Calcifer (Claude Code) interroga quando glielo chiedi.

## Prima di iniziare: leggi qui
- Il server MCP è **di terzi**: `jorgeschnura/google-health-mcp` su GitHub, licenza **MIT**.
  È un **progetto giovane** (al momento della stesura un solo commit): leggi il codice o fallo leggere a Calcifer
  prima di usarlo, e controlla che chiami solo i server di Google.
- Sono **dati di salute**: restano sul tuo PC. Non metterli nella wiki, nel quaderno o in file che sincronizzi o pubblichi.
- Uso consigliato: **sola lettura** e **solo su richiesta** ("Calcifer, come ho dormito?").
  Calcifer non deve scrivere niente su Google né leggere i dati senza che tu lo chieda.

## Requisiti
- Python **3.10 o più recente**, Git.
- Un account Google con il bracciale Fitbit collegato.
- Un progetto su **Google Cloud** (gratuito per questo uso).

## Passo 1: progetto Google Cloud
1. Vai su console.cloud.google.com e crea un progetto nuovo, con un nome a tua scelta.
2. In "API e servizi" abilita la **Google Health API**.
3. In "Schermata di consenso OAuth" scegli il tipo **Esterno**, compila nome dell'app ed email di contatto
   e aggiungi te stesso fra gli **utenti di test**.
4. In "Credenziali" crea un **ID client OAuth** di tipo **App desktop** e scarica il file JSON.
   Mettilo in una cartella tua, fuori da ogni cartella sincronizzata o pubblicata. È una chiave: non condividerla.

Il server chiede solo permessi di **lettura** (scope `...readonly` per sonno, misure, attività e ritmo irregolare)
più nome ed email dell'account per il login.

## Passo 2: installare il server MCP
In un ambiente Python a parte, per non mescolare le librerie:
```
git clone https://github.com/jorgeschnura/google-health-mcp
cd google-health-mcp
python -m venv env
env\Scripts\pip install -e . "mcp<2"
```
**Nota provata:** con la libreria `mcp` versione 2.x il server non parte; serve `mcp<2`.

## Passo 3: autorizzare l'accesso
```
set GOOGLE_HEALTH_CLIENT_SECRET=C:\percorso\del\client_secret.json
env\Scripts\google-health-mcp-auth
```
Si apre il browser: accedi con il tuo account Google e accetta. Il token viene salvato in `%USERPROFILE%\.google-health-mcp\`
(cartella da non aprire, non copiare e non pubblicare). Per rifare l'autorizzazione: `google-health-mcp-auth --force`.

## Passo 4: collegarlo a Claude Code
Il README del progetto spiega la configurazione per Claude Desktop. Per Claude Code si usa `claude mcp add`, per esempio:
```
claude mcp add google-health --scope user -- C:\percorso\google-health-mcp\env\Scripts\google-health-mcp.exe
```
(controlla la sintassi con `claude mcp add --help`). Poi apri Claude Code e chiedi "come ho dormito stanotte?".

## La scadenza dei 7 giorni
Con l'app Google in modalità **"Test"**, Google fa scadere l'autorizzazione dopo circa **7 giorni**: Calcifer smette di
leggere i dati e serve di nuovo `google-health-mcp-auth --force`.
Per renderla stabile bisogna **pubblicare l'app** ("In produzione") nella schermata di consenso OAuth: Google chiede
una **pagina con l'informativa sulla privacy** e la verifica del dominio dove la pubblichi. Valuta se ti conviene:
per un uso personale puoi anche rifare l'autorizzazione ogni settimana.

## Regole da dare a Calcifer
Aggiungi al tuo `CLAUDE.md` qualcosa come:
> I dati del bracciale si leggono solo quando li chiedo, con gli strumenti di sola lettura del server google-health.
> Non copiarli in memoria, nel quaderno o nella wiki. Non aprire la cartella `.google-health-mcp`.

## Con il modulo Alexa
Il modulo Alexa risponde su sonno, battito e passi solo se un tuo programma scrive questi dati in un file
(formato nel README del modulo Alexa). Questo pacchetto non include quel programma. Ricorda che chiunque in stanza
può chiedere ad Alexa i tuoi dati di salute.
