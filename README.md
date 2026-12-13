# HomeWork 1 – Paper trading a microservizi

Sistema di paper trading (compravendita simulata di azioni) composto da quattro microservizi Python (FastAPI + SQLAlchemy), ognuno con il proprio database PostgreSQL.

| Servizio    | Cosa fa                                                                  | Porta sul PC | Database      |
|-------------|--------------------------------------------------------------------------|--------------|---------------|
| users       | registra, legge e cancella gli utenti (identificati dall'email)          | 8001         | users-db      |
| market-data | watchlist degli utenti, prezzi giornalieri da yfinance, raccolta serale  | 8002         | market-db     |
| orders      | riceve gli ordini, legge il prezzo da market-data, li manda a portfolio  | 8003         | orders-db     |
| portfolio   | portafogli (cash e azioni), applica gli ordini ricevuti via gRPC         | 8004 (+ gRPC 50051 interno) | portfolio-db |

Comunicazione: orders → portfolio usa **gRPC**; tutte le altre chiamate sono **REST/HTTP** (orders → market-data, portfolio → users).

## Requisiti

- Docker Desktop (o Docker Engine) con Docker Compose
- Connessione a Internet (market-data scarica i prezzi da Yahoo Finance tramite yfinance)

## Avvio

Dalla cartella principale del progetto:

```
docker compose up --build
```

Il primo avvio scarica l'immagine `postgres:17` e costruisce le quattro immagini. Ogni servizio parte solo quando il suo database è pronto (healthcheck con `pg_isready`).

Spegnimento:

```
docker compose down
```

Spegnimento con cancellazione di tutti i dati (database ricreati da zero al prossimo avvio):

```
docker compose down -v
```

Log di un solo servizio:

```
docker compose logs -f orders
```

## API

### users (http://localhost:8001)

| Metodo e percorso       | Descrizione                           | Risposte                                   |
|-------------------------|---------------------------------------|--------------------------------------------|
| `POST /users`           | registra `{"email", "name"}`          | 201 creato, 200 se già registrato          |
| `GET /users/{email}`    | legge un utente                       | 200, 404 se non esiste                     |
| `DELETE /users/{email}` | cancella prima il portafoglio (in portfolio), poi l'utente | 204 (anche se era già cancellato), 503 se portfolio non risponde (utente non cancellato: riprovare) |
| `GET /health`           | stato del servizio                    | 200                                        |

### market-data (http://localhost:8002)

| Metodo e percorso                       | Descrizione                                                   | Risposte                                        |
|-----------------------------------------|---------------------------------------------------------------|-------------------------------------------------|
| `POST /watchlist/{email}/{symbol}`      | segue un simbolo e scarica l'ultimo mese di prezzi            | 201, 200 se già seguito, 404 simbolo sconosciuto, 503 fonte non raggiungibile |
| `GET /watchlist/{email}`                | simboli seguiti da un utente                                  | 200                                             |
| `DELETE /watchlist/{email}/{symbol}`    | smette di seguire un simbolo                                  | 204 (anche se non era seguito)                  |
| `GET /prices/{symbol}/last`             | ultima chiusura con la sua data e il campo `stale`            | 200, 404 nessun prezzo                          |
| `GET /prices/{symbol}/average?days=N`   | media delle ultime N chiusure (N ≥ 1, default 5)              | 200, 404 nessun prezzo, 422 N non valido        |
| `POST /collections`                     | avvia subito una raccolta dei prezzi                          | 201                                             |
| `GET /collections/last`                 | esito dell'ultima raccolta (simboli ok e falliti)             | 200, 404 nessuna raccolta                       |
| `GET /health`                           | stato del servizio                                            | 200                                             |

La raccolta automatica gira all'avvio e poi ogni sera alle 22:30 (Europe/Rome): riscarica gli ultimi 5 giorni di ogni simbolo presente in almeno una watchlist. `stale` è `true` quando l'ultima chiusura ha più di 3 giorni.

### portfolio (http://localhost:8004)

| Metodo e percorso        | Descrizione                                            | Risposte                                  |
|--------------------------|--------------------------------------------------------|-------------------------------------------|
| `POST /portfolio`        | apre un portafoglio `{"user"}` con 10.000 USD          | 201, oppure il portafoglio già esistente; 404 utente inesistente, 503 users non raggiungibile |
| `GET /portfolio/{user}`  | cash e quantità di ogni simbolo                        | 200, 404 nessun portafoglio               |
| `DELETE /portfolio/{user}` | cancella il portafoglio (chiamato da users quando si cancella l'utente) | 204, 404 nessun portafoglio |
| `GET /health`            | stato del servizio                                     | 200                                       |

Servizio gRPC interno (porta 50051): `Make_order.SendOrder`, usato solo da orders.

### orders (http://localhost:8003)

| Metodo e percorso        | Descrizione                                                                | Risposte                                   |
|--------------------------|----------------------------------------------------------------------------|--------------------------------------------|
| `POST /orders`           | invia un ordine `{"user", "symbol", "operation": "buy"/"sell", "quantity"}`; header obbligatorio `Idempotency-Key` | 201 con l'esito (`executed`, `reason`), lo stesso ordine se la chiave è già stata usata; 400 chiave mancante, 404 nessun prezzo, 422 prezzo vecchio, 503 servizio non raggiungibile |
| `GET /orders/{id}`       | legge un ordine                                                            | 200, 404                                   |
| `GET /orders?data={email}` | ordini di un utente (senza parametro: tutti gli ordini)                  | 200                                        |
| `GET /health`            | stato del servizio                                                         | 200                                        |

## Esempio completo (PowerShell)

```
Invoke-RestMethod -Method Post -Uri http://localhost:8001/users -ContentType "application/json" -Body '{"email":"prova@test.it","name":"Prova"}'
Invoke-RestMethod -Method Post -Uri http://localhost:8002/watchlist/prova@test.it/AAPL
Invoke-RestMethod -Method Post -Uri http://localhost:8004/portfolio -ContentType "application/json" -Body '{"user":"prova@test.it"}'
Invoke-RestMethod -Method Post -Uri http://localhost:8003/orders -ContentType "application/json" -Headers @{"Idempotency-Key"="ordine-1"} -Body '{"user":"prova@test.it","symbol":"AAPL","operation":"buy","quantity":2}'
Invoke-RestMethod -Uri http://localhost:8004/portfolio/prova@test.it
```

Con curl:

```
curl -X POST localhost:8001/users -H "Content-Type: application/json" -d '{"email":"prova@test.it","name":"Prova"}'
curl -X POST localhost:8002/watchlist/prova@test.it/AAPL
curl -X POST localhost:8004/portfolio -H "Content-Type: application/json" -d '{"user":"prova@test.it"}'
curl -X POST localhost:8003/orders -H "Content-Type: application/json" -H "Idempotency-Key: ordine-1" -d '{"user":"prova@test.it","symbol":"AAPL","operation":"buy","quantity":2}'
curl localhost:8004/portfolio/prova@test.it
```

Rimandando lo stesso ordine con la stessa `Idempotency-Key` si ottiene lo stesso esito, e il portafoglio non viene modificato una seconda volta.

## Log

Ogni servizio scrive i log su stdout (`docker compose logs`). Ogni richiesta HTTP ha un request id: quello dell'header `X-Request-ID`, se presente, altrimenti uno generato; l'id compare nei log e torna nell'header della risposta. In orders e portfolio la riga di log di un ordine riporta la sua `Idempotency-Key`.

## Relazione

Vedi [REPORT.md](REPORT.md).
