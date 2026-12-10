---
name: salva-quaderno
description: Salva una voce nel quaderno condiviso con Claude in chat. Usala quando l'utente dice "salva" o "salva per la chat".
---

# Salva nel quaderno

1. `cd "$env:USERPROFILE\Desktop\quaderno"` e `git pull --rebase`.
2. Leggi il `CLAUDE.md` del quaderno e seguine le regole per nome del file, formato e contenuto.
3. Scrivi la voce in `diario/` (e aggiorna `progetti/` se serve, segnando "superato da…" senza cancellare). Mai dati di altre persone, chiavi, IBAN, carte o documenti d'identità.
4. `git add`, commit (con le righe di attribuzione indicate nella sessione) e `git push`. Controlla con `git status` che non resti nulla.
5. Di' all'utente in una riga cosa hai salvato.
