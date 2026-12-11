---
name: buonanotte
description: Routine di fine giornata di Vegapunk. Usala quando l'utente scrive "buonanotte" (o /buonanotte): memoria, quaderno, GitHub e riepilogo della giornata.
---

# Buonanotte

Segui questi passi in quest'ordine.

1. **Ora reale:** controlla data e ora del PC (`Get-Date`).
2. **Memoria:** aggiorna la memoria con quanto fatto oggi (schede collegate, `in-sospeso.md` e `%USERPROFILE%\Desktop\Vegapunk\agenda\agenda.json` se cambiano voci o impegni).
3. **Quaderno:** il controllo va fatto SEMPRE, prima di decidere "niente di nuovo". Se usi il diario automatico (`%USERPROFILE%\Desktop\quaderno\strumenti\diario-automatico.py`), confronta `%USERPROFILE%\Desktop\Vegapunk\cose-fatte.md` con il diario lanciando `python "$env:USERPROFILE\Desktop\quaderno\strumenti\diario-automatico.py" --prova --fino-a-oggi` (mostra le righe di cose-fatte non ancora nel quaderno). Se ci sono righe nuove o oggi è successo altro, scrivi una voce di diario nel quaderno condiviso con la chat seguendo il comando `salva-quaderno`, senza aspettare che l'utente dica "salva"; poi commit e push, e segna il giorno come coperto con `python "$env:USERPROFILE\Desktop\quaderno\strumenti\diario-automatico.py" --segna-coperte AAAA-MM-GG` (data di oggi), così lo script automatico non ripete le stesse righe. Salta solo se il controllo dà 0 righe nuove e non è successo altro. Se non usi il diario automatico, scrivi la voce solo se oggi è successo qualcosa di nuovo.
4. **GitHub:** controlla se le regole e gli agenti di Vegapunk (`%USERPROFILE%\Desktop\Vegapunk`) o i programmi che l'utente ha approvato sono cambiati. Se sì, caricali sul loro repository privato: solo i file già approvati (l'elenco è nel `.gitignore` di ogni cartella), mai dati personali o chiavi. Se ci sono file nuovi fuori dall'elenco approvato, chiedi prima di includerli. Se non è cambiato nulla, non caricare niente e dillo. Nei commit usa le righe di attribuzione indicate nella sessione.
5. **Riepilogo:** poche righe su cosa si è fatto oggi, poi la buonanotte.

<!-- Passi facoltativi: togli il commento e adattali solo se ti servono.
6. **Domani:** se c'è un turno o un impegno presto domani (agenda o file dei turni), ricordalo in UNA riga, senza prediche.
7. **Apparecchi di casa:** spegni la TV o le luci con il comando che usi di solito (scrivilo qui).
8. **PC, per ultimo:** se l'utente lo vuole, metti il PC in standby o spegnilo. Se è in corso un test, un download o un lavoro non salvato, chiedi prima. Avvisa e aspetta circa un minuto prima di farlo. Mai spegnere un server o un altro computer da qui.
-->
