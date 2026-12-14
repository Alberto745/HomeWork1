# Relazione Homework 1 DSBD – Paper trading a microservizi

**Gruppo:** Christian Cultraro (matricola 1000036514) · Alberto De Luca (matricola 1000044451) — **Repository:** https://github.com/Alberto745/HomeWork1 (tag `hw1`)

## 1. Architettura e scelte progettuali

Quattro servizi FastAPI, ciascuno in un proprio container e con il **proprio database PostgreSQL** (`postgres:17`, un volume ciascuno). Nessun servizio apre il database di un altro: i dati altrui si raggiungono solo tramite l'API del servizio che li possiede.

```mermaid
flowchart LR
    C[client] -->|REST| U[users :8001]
    C -->|REST| M[market-data :8002]
    C -->|REST| O[orders :8003]
    C -->|REST| P[portfolio :8004]
    O -->|REST: ultima chiusura| M
    O -->|gRPC: SendOrder| P
    P -->|REST: utente esiste?| U
    U -->|REST: cancella portafoglio| P
    M -->|yfinance, 1 volta al giorno| Y[(Yahoo Finance)]
    U --- DU[(users-db)]
    M --- DM[(market-db)]
    O --- DO[(orders-db)]
    P --- DP[(portfolio-db)]
```

| Servizio | Responsabilità | Dati posseduti |
|---|---|---|
| users | registra, legge e cancella utenti (chiave: email) | `users` |
| market-data | watchlist, prezzi giornalieri, raccolta serale, ultima chiusura, media su N giorni | `watchlist`, `prices`, `collection_runs` |
| orders | riceve l'ordine, legge il prezzo, lo fa applicare a portfolio, ne salva l'esito con prezzo e data | `orders` |
| portfolio | apre il portafoglio con 10.000 USD, applica gli ordini, cancella il portafoglio | `portfolios` (cash e quantità per simbolo), `received_orders` |

**Scelte principali e alternative.**
- **Un database per servizio** invece di uno condiviso: gli schemi restano indipendenti, ma non esistono transazioni né chiavi esterne tra servizi (`orders.user` non è una foreign key). Gli invarianti vanno difesi dentro il servizio che possiede il dato (sez. 3).
- **FastAPI + SQLAlchemy ORM** con una `Session` per richiesta e schemi Pydantic in ingresso e in uscita. Le operazioni ripetibili usano i vincoli del database come arbitro (`IntegrityError` + rollback).
- **gRPC solo per orders → portfolio**, come richiesto; REST per il resto, perché si prova direttamente con curl.
- **Comunicazione diretta e sincrona**, senza broker: se un servizio chiamato non risponde, il chiamante restituisce 503 e il client può ritentare.
- **Configurazione da variabili d'ambiente** (URL dei servizi e dei database, timeout, tentativi). In Compose i servizi si raggiungono per nome (`users:8001`, `portfolio:50051`); un healthcheck con `pg_isready` fa partire ogni servizio solo quando il suo database è pronto.
- **Log e request id**: stesso formato su stdout in tutti i servizi. users e market-data assegnano a ogni richiesta l'id dell'header `X-Request-ID` (o un UUID) e lo inoltrano nelle chiamate verso altri servizi; in orders e portfolio le righe di un ordine riportano la sua `Idempotency-Key`.

**Cancellazione di un utente.** Si cancella anche il portafoglio. `DELETE /users/{email}` chiama **prima** `DELETE /portfolio/{email}` e solo se portfolio conferma (204, oppure 404 se il portafoglio non c'era) cancella l'utente; se portfolio non risponde, l'utente non viene cancellato e il client riceve 503. L'ordine è voluto: lo stato intermedio possibile è "portafoglio cancellato, utente presente", che un nuovo tentativo completa, mai un portafoglio senza utente che nessuno ripulisce. Senza transazione tra i due servizi resta un caso scoperto (users si ferma tra i due passi e il client non ritenta); lo coprirebbero un evento su un broker con consumer idempotente o una saga. Abbiamo scartato il portafoglio "congelato", che avrebbe lasciato dati irraggiungibili. La watchlist dell'utente in market-data resta.

## 2. Chiamate remote e idempotenza

Dopo un timeout il chiamante non sa se l'operazione è stata eseguita: per questo si ritentano solo le chiamate idempotenti, o rese tali da una chiave.

| Chiamata | Timeout | Tentativi | Idempotente | Se fallisce |
|---|---|---|---|---|
| orders → market-data `GET /prices/{s}/last` | 2 s | 3, pausa 0,5 s · n | sì (lettura) | 503; 404 se nessun prezzo; 422 se `stale` |
| orders → portfolio gRPC `SendOrder` | deadline 5 s | 1 (nessun retry automatico) | sì, grazie alla chiave | 503: il client ritenta con la stessa chiave |
| portfolio → users `GET /users/{email}` | 2 s | 3 | sì (lettura) | 503; 404 se l'utente non esiste |
| users → portfolio `DELETE /portfolio/{email}` | 2 s | 3 | sì | 503, utente non cancellato |
| market-data → yfinance | 10 s | 3, pausa 2 s · n | sì; upsert su `(symbol, day)` | 503 sul "segui"; simbolo contato tra i falliti nella raccolta |

**Idempotenza dell'ordine (invariante 2).** Il client sceglie una chiave e la manda nell'header `Idempotency-Key` a ogni tentativo; senza chiave orders risponde 400. orders cerca prima la chiave nella propria tabella (colonna `request_key`, unica): se l'ordine c'è già, restituisce l'esito salvato senza richiamare nessuno. Altrimenti legge il prezzo e invia l'ordine a portfolio con la chiave. portfolio cerca la chiave in `received_orders` (chiave primaria): se l'ha già vista restituisce l'esito memorizzato, altrimenti applica l'ordine e scrive la riga di `received_orders` **nella stessa transazione** che modifica cash e quantità. Così ogni chiave modifica il portafoglio al massimo una volta.

**Semantica dei fallimenti.** La chiamata gRPC non viene ritentata da orders (semantica at-most-once sulla singola chiamata). Se va in timeout, l'ordine può essere stato applicato oppure no: orders risponde 503 senza salvare nulla, e il client ritenta con la stessa chiave. A quel punto portfolio, se l'aveva applicato, restituisce l'esito memorizzato e orders lo salva. Il risultato complessivo è at-least-once lato client + deduplicazione in portfolio = **un'applicazione per chiave**. Lo stesso vale se orders si ferma dopo la risposta di portfolio e prima del proprio commit.

**users e market-data.** Ripetere `POST /users` dà 201 la prima volta e 200 dopo; `DELETE /users` e `DELETE /watchlist` rispondono sempre 204, perché un 404 dopo una risposta persa farebbe credere al client che l'operazione sia fallita. Seguire due volte un simbolo dà 201 poi 200 (chiave `(email, symbol)`); riscaricare un giorno di prezzi aggiorna la riga invece di duplicarla.

## 3. Richieste concorrenti

| Conflitto | Chi decide |
|---|---|
| Due ordini sullo stesso portafoglio | `SELECT ... FOR UPDATE` sulla riga del portafoglio: il secondo aspetta il commit del primo e legge cash e quantità aggiornati |
| Due invii contemporanei dello stesso ordine | chiave primaria di `received_orders` in portfolio e `request_key` unica in orders: il secondo insert fallisce con `IntegrityError`, si fa rollback e si restituisce l'esito del primo |
| Due registrazioni della stessa email, due "segui" dello stesso simbolo, due aperture di portafoglio | vincoli di chiave primaria o unicità + `IntegrityError` |
| Cancellazione del portafoglio durante un ordine | la `DELETE` aspetta il lock della riga; un ordine successivo non trova il portafoglio ed è rifiutato |

Il caso critico è il **check-then-act** sul saldo: FastAPI esegue gli handler in un pool di thread e il server gRPC ha 10 worker, quindi due ordini dello stesso utente possono leggere lo stesso cash, superare entrambi il controllo e scrivere ognuno il proprio valore, perdendo un aggiornamento. Con il lock di riga, controllo e scrittura avvengono nella stessa transazione e nessun altro ordine può modificare il portafoglio nel mezzo: valgono quindi l'invariante 1 (saldi non negativi: il codice rifiuta l'ordine se cash o quantità non bastano, e il vincolo `CHECK cash >= 0` fa da ultima difesa) e l'invariante 3 (ogni ordine eseguito cambia il cash esattamente una volta, insieme alla sua riga di `received_orders`). Alternativa considerata: un controllo ottimistico con colonna di versione, che invece di far attendere il secondo ordine lo rifiuta; abbiamo preferito il lock perché non scarta ordini validi. Il cash è un `float`: per valori monetari reali useremmo un tipo decimale.

## 4. Fonte esterna

**Fonte e chiamate.** yfinance legge i dati di Yahoo Finance senza API key; Yahoo non pubblica un piano con limiti, quindi teniamo il numero di chiamate al minimo:
- quando un utente segue un simbolo, market-data scarica l'ultimo mese (1 chiamata), così `last` e `average` funzionano subito;
- la raccolta fa **una chiamata per simbolo distinto** nelle watchlist (`SELECT DISTINCT symbol`), indipendentemente da quanti utenti lo seguono.

Con S simboli si fanno circa S chiamate al giorno (al più 3·S con i tentativi), più una per ogni nuovo "segui". Twelve Data, l'alternativa suggerita, ha nel piano gratuito limiti giornalieri e al minuto e richiede una chiave; con yfinance evitiamo la chiave ma accettiamo una fonte non ufficiale.

**Frequenza.** La raccolta parte all'avvio del servizio e poi ogni sera alle **22:30 ora italiana**, dopo la chiusura di NYSE; gira in un thread avviato dal `lifespan` di FastAPI e riscarica ogni volta gli **ultimi 5 giorni**, salvati con upsert su `(symbol, day)`.

**Se la raccolta fallisce o salta un giorno.** Un simbolo che fallisce non ferma gli altri; ogni raccolta scrive in `collection_runs` inizio, fine, simboli riusciti e falliti, e un log per ogni errore. Se il servizio era spento o una raccolta è fallita, la successiva (o quella all'avvio) riscarica 5 giorni e **ricopre i buchi** senza doppioni; si può anche forzare con `POST /collections`.

**Come se ne accorge il client.** `GET /prices/{symbol}/last` restituisce la data dell'ultima chiusura e il campo **`stale`**, vero se è più vecchia di 3 giorni (soglia scelta perché un normale fine settimana non la superi). orders rifiuta un ordine con prezzo `stale` (422) invece di eseguirlo a un prezzo vecchio. `GET /collections/last` mostra quando è avvenuta l'ultima raccolta e quanti simboli sono falliti.
