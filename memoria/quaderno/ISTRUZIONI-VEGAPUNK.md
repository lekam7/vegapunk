# Messaggio da incollare a Vegapunk (una volta sola)

Prima crea su GitHub un repository **privato** (per esempio `quaderno`) e copiaci i file di questa cartella.
Poi copia tutto il testo qui sotto, sostituisci `{UTENTE}` e `{QUADERNO}` con il tuo nome utente GitHub e il nome del repository, e incollalo in Claude Code, dentro la cartella `Vegapunk`:

---

Voglio collegarti al mio quaderno condiviso su GitHub, così sai cosa ho discusso con Claude sul telefono.

1. Controlla se Git è installato (`git --version`). Se manca, installalo con `winget install --id Git.Git -e`.
2. Clona il repository privato https://github.com/{UTENTE}/{QUADERNO} nella cartella `quaderno` sul Desktop. Se chiede di accedere a GitHub, guidami nel login dal browser.
3. Se il file CLAUDE.md di questa cartella non ha già una sezione "Memoria unificata" (quella del modello `CLAUDE.example.md` va bene così), aggiungi in fondo (crealo se non esiste) questa sezione:

## Memoria unificata
- All'inizio di ogni sessione: entra in `%USERPROFILE%\Desktop\quaderno`, fai `git pull` e segui le regole del suo `CLAUDE.md` (leggi profilo.md e gli ultimi file del diario).
- Quando dico "salva" o "salva per la chat": scrivi il riassunto in `quaderno/diario/` seguendo quelle regole, poi `git pull --rebase`, commit e push.

4. Poi leggi subito le note del quaderno e dimmi in due righe cosa hai trovato.

---
