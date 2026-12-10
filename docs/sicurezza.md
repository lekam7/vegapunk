# Sicurezza: leggi prima di usare Calcifer e i moduli

Calcifer lavora sul tuo computer con i permessi che gli dai. Queste regole servono a non perdere dati e a non
pubblicare per errore cose tue.

## 1. Chiavi e token mai su GitHub
- File come `config.json`, `tinytuya.json`, la cartella `tuya\`, `alexa-config.json`, `clima-token.json`,
  `config.env`, la cartella `.google-health-mcp` contengono **chiavi o dati tuoi**. Restano solo sul tuo computer.
- Il file `.gitignore` di questo progetto li esclude già. Se fai una copia ("fork") del progetto, **non toglierli**
  dal `.gitignore` e non caricare mai quei file, nemmeno in un repository privato.
- Chi ha le chiavi Tuya può comandare i tuoi dispositivi. Se pensi che una chiave sia finita online, **cambiala
  subito** sul sito del servizio (Tuya, Amazon, Google).
- Nelle regole di Calcifer c'è già: non aprire `config.env` né file con chiavi o token.

## 2. Il quaderno resta privato
Il quaderno condiviso contiene il tuo profilo, il diario delle conversazioni e lo stato dei tuoi progetti.
Deve stare in un repository GitHub **privato**. Non renderlo mai pubblico, neanche per poco.

## 3. Tailscale Funnel: un indirizzo pubblico su internet
- Il modulo Alexa ha bisogno di un indirizzo https raggiungibile da Amazon: Tailscale **Funnel** lo rende
  **pubblico**, cioè raggiungibile da chiunque su internet.
- Pubblica **solo** il percorso `/alexa`, mai altre pagine del server (per esempio il Lab o altri programmi).
- Funnel è ancora in **beta**: può cambiare o avere problemi.
- Il programma della skill controlla firma, data e skill_id di ogni richiesta: non togliere questi controlli.

## 4. L'assistente sul server: solo strumenti di lettura
Quando Calcifer risponde da Alexa o da un'attività automatica, deve avere **solo lo strumento di lettura**
(`--allowedTools Read`) e solo sulle cartelle che servono. Non dargli strumenti di scrittura, comandi o accesso
a cartelle con chiavi, dati di lavoro o di salute. Il controllo a distanza (`calcifer-remoto.ps1`) è facoltativo:
attivalo solo con l'accesso in due passaggi sul tuo account Claude.

## 5. Attenzione a ciò che si dice ad Alexa
**Chiunque sia nella stanza può parlare ad Alexa**: ospiti, bambini, anche la TV. Può chiedere i tuoi turni,
la tua agenda e, se li hai collegati, i tuoi dati di salute. Non mettere nell'agenda cose che non diresti ad alta
voce, e metti nell'elenco "da non toccare" gli apparecchi critici (presa del PC, caldaia).

## 6. Niente dati di lavoro o di salute nella wiki
La wiki e il quaderno sono per conoscenze generali, progetti e decisioni. Non metterci pratiche di lavoro, dati
di altre persone (nomi, indirizzi, targhe, documenti) o dati di salute. Le cartelle con questi dati vanno
nell'elenco delle **cartelle vietate** del tuo `CLAUDE.md`: Calcifer non le apre, non le legge e non le elenca.
Per provare i programmi usa solo dati inventati.

## 7. Librerie non ufficiali
`tinytuya` (Tuya) e `connectlife` (condizionatori Hisense) **non sono dei produttori**. Tuya o Hisense possono
cambiare il loro servizio in ogni momento e il programma può smettere di funzionare senza preavviso. Anche la
prova gratuita di Tuya IoT Core **scade** e va rinnovata a mano.

## 8. Cose che Calcifer fa solo con il tuo sì
Le regole di base gli chiedono di domandare prima di: inviare mail o messaggi, spendere soldi, pubblicare online,
cancellare file che non ha creato lui. Non togliere queste righe dal tuo `CLAUDE.md`.

## 9. Se trovi un problema di sicurezza nel progetto
Non scriverlo in una Issue pubblica con i dettagli: apri una Issue chiedendo un contatto privato, oppure usa la
funzione "Report a vulnerability" di GitHub se è attiva.
