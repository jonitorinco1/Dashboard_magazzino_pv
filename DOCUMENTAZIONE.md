# Dashboard Magazzino Postvendita — Documentazione di Progetto

**Versione:** 0.1.0
**Autore:** Alessio Mastoro
**Ultimo aggiornamento:** 2026-03-03

---

## Indice

1. [Obiettivo del progetto](#1-obiettivo-del-progetto)
2. [Contesto operativo](#2-contesto-operativo)
3. [Architettura generale](#3-architettura-generale)
4. [Stack tecnologico](#4-stack-tecnologico)
5. [Struttura del repository](#5-struttura-del-repository)
6. [Modello dati](#6-modello-dati)
7. [Sorgenti dati e integrazione](#7-sorgenti-dati-e-integrazione)
8. [ETL e sincronizzazione](#8-etl-e-sincronizzazione)
9. [API REST](#9-api-rest)
10. [Frontend — Dashboard](#10-frontend--dashboard)
11. [Sicurezza e audit](#11-sicurezza-e-audit)
12. [Avvio del progetto](#12-avvio-del-progetto)
13. [Deploy su Nutanix](#13-deploy-su-nutanix)
14. [Migrazione a SQL Server](#14-migrazione-a-sql-server)
15. [Roadmap e sviluppi futuri](#15-roadmap-e-sviluppi-futuri)
16. [Glossario](#16-glossario)

---

## 1. Obiettivo del progetto

La **Dashboard Magazzino Postvendita** nasce dall'esigenza di avere una visione unica, in tempo quasi reale, dello stato operativo di ogni ordine che transita attraverso il reparto magazzino e postvendita. Prima di questo strumento, le informazioni erano frammentate su sistemi diversi — il gestionale Oracle (ORDCL), il sistema di rilevazione badge degli operatori e fogli di lavoro manuali — rendendo difficile rispondere rapidamente a domande come:

- *L'ordine X è stato già imballato o è ancora in picking?*
- *Qual è lo stato di tutti gli ordini urgenti della settimana?*
- *Chi ha eseguito il picking dell'ordine Y e quando?*
- *Quanti ordini sono pronti ma in attesa di spedizione?*

La dashboard risolve questo problema aggregando tutte le informazioni in un'unica tabella di appoggio, aggiornata automaticamente ogni pochi minuti, e presentandole in un'interfaccia web accessibile da browser senza necessità di installare software sul client.

---

## 2. Contesto operativo

Il flusso di un ordine nel reparto postvendita attraversa le seguenti fasi sequenziali:

```
ORDCL (apertura ordine)
        │
        ▼
  Passaggio a Magazzino
        │
        ▼
     Picking          ← eventi Badge (inizio / fine)
        │
        ▼
  Lavorazioni / Chk Verniciatura   ← eventi Badge
        │
        ▼
     Imballo          ← eventi Badge
        │
        ▼
  Pronto per Spedizione
        │
        ▼
    Spedizione         ← ORDCL
        │
        ▼
    Fatturazione       ← ORDCL
```

Ogni fase produce dati su sistemi diversi. La dashboard li raccoglie tutti e li presenta in un'unica riga per ordine, con un indicatore visivo (semaforo) che sintetizza lo stato complessivo dell'ordine.

---

## 3. Architettura generale

Il sistema è composto da tre livelli principali, ognuno eseguito come container Docker indipendente:

```
┌─────────────────────────────────────────────────────────┐
│                     Browser utente                      │
└───────────────────────────┬─────────────────────────────┘
                            │ HTTP (porta 3000)
┌───────────────────────────▼─────────────────────────────┐
│              Frontend  (React + Nginx)                  │
│  - Tabella ordini con colonne per sezione               │
│  - Filtri e ordinamenti                                 │
│  - Drawer dettaglio con timeline e audit                │
└───────────────────────────┬─────────────────────────────┘
                            │ HTTP /api (porta 8000)
┌───────────────────────────▼─────────────────────────────┐
│              Backend  (FastAPI + Python)                │
│  - API REST per lettura e modifica dati                 │
│  - Scheduler ETL (APScheduler)                         │
│  - Job sync ORCL, Badge, ricalcoli                     │
└────────────────┬────────────────────────────────────────┘
                 │ SQLAlchemy ORM
┌────────────────▼────────────────────────────────────────┐
│              Database  (PostgreSQL / SQL Server)        │
│  - dash_order_status   (tabella principale)            │
│  - dash_adhoc_audit    (log modifiche manuali)         │
│  - dash_sync_log       (log esecuzioni ETL)            │
└─────────────────────────────────────────────────────────┘
         ▲                        ▲
         │ query delta            │ eventi
┌────────┴───────┐       ┌────────┴───────┐
│  Oracle ORDCL  │       │  Sistema Badge │
└────────────────┘       └────────────────┘
```

La scelta di una **tabella denormalizzata** (`dash_order_status`) come livello di appoggio è deliberata: permette query veloci dalla dashboard senza dover eseguire join complessi in tempo reale sui sistemi sorgente, che possono essere lenti o soggetti a restrizioni di carico.

---

## 4. Stack tecnologico

| Livello | Tecnologia | Versione | Motivazione |
|---|---|---|---|
| Frontend | React | 18 | Libreria UI matura, ottima per tabelle con molte colonne |
| Frontend build | Vite | 5 | Build veloce, ottimo DX |
| UI Components | Ant Design | 5 | Componenti enterprise (Table, Drawer, Timeline, Form) |
| Serve statico | Nginx | alpine | Leggero, proxy verso il backend |
| Backend | Python + FastAPI | 3.12 / 0.115 | Async, documentazione automatica OpenAPI, tipizzazione |
| ORM | SQLAlchemy | 2.0 | Astrae il DB: stesso codice su PostgreSQL e SQL Server |
| Scheduler | APScheduler | 3.10 | Integrazione nativa con FastAPI lifespan |
| DB sviluppo | PostgreSQL | 16 | Open source, affidabile, ottimo supporto SQLAlchemy |
| DB produzione | SQL Server | — | Standard aziendale, supportato tramite pyodbc |
| Containerizzazione | Docker + Compose | — | Portabilità, semplicità di deploy su Nutanix AHV |
| Connettore Oracle | oracledb | 2.4 | Thin mode: non richiede Oracle Instant Client |

---

## 5. Struttura del repository

```
Dashboard_magazzino_pv/
│
├── backend/                        # Servizio API + ETL
│   ├── app/
│   │   ├── main.py                 # Entry point FastAPI + lifespan scheduler
│   │   ├── core/
│   │   │   └── config.py           # Configurazione tramite variabili d'ambiente
│   │   ├── db/
│   │   │   ├── base.py             # Base dichiarativa SQLAlchemy
│   │   │   └── session.py          # Engine, SessionLocal, dependency get_db
│   │   ├── models/
│   │   │   └── order_status.py     # Modelli ORM: OrderLineStatus, AdhocAudit, SyncLog
│   │   ├── schemas/
│   │   │   └── order_status.py     # Schemi Pydantic (input/output API)
│   │   ├── api/
│   │   │   ├── __init__.py         # Router principale /api
│   │   │   ├── orders.py           # Endpoint ordini (GET lista, GET dettaglio, POST adhoc)
│   │   │   └── sync.py             # Endpoint sync (GET status, POST run)
│   │   └── etl/
│   │       ├── connectors.py       # OracleConnector, BadgeConnector (+ stub)
│   │       ├── sync_orcl.py        # Job: upsert da Oracle → dash_order_status
│   │       ├── sync_badge.py       # Job: ingest eventi Badge
│   │       ├── recompute.py        # Job: ricalcolo campi derivati
│   │       └── scheduler.py        # APScheduler setup e avvio
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                       # Applicazione React
│   ├── src/
│   │   ├── api/
│   │   │   └── client.js           # Chiamate HTTP verso il backend
│   │   ├── components/
│   │   │   ├── FilterBar.jsx       # Barra filtri (base + avanzati)
│   │   │   ├── OrderTable.jsx      # Tabella principale con colonne per sezione
│   │   │   ├── DetailDrawer.jsx    # Pannello laterale: anagrafica, timeline, audit
│   │   │   └── AdhocEditModal.jsx  # Modal modifica campi adhoc
│   │   ├── App.jsx                 # Layout applicazione
│   │   └── main.jsx                # Entry point React
│   ├── index.html
│   ├── vite.config.js
│   ├── nginx.conf                  # Config Nginx: SPA routing + proxy /api
│   └── Dockerfile                  # Multi-stage: build Node → serve Nginx
│
├── docker-compose.yml              # Orchestrazione: db + backend + frontend
├── .env                            # Variabili d'ambiente (non committato)
├── .env.example                    # Template variabili d'ambiente
├── .gitignore
└── DOCUMENTAZIONE.md               # Questo documento
```

---

## 6. Modello dati

### 6.1 Tabella principale: `dash_order_status`

È il cuore del sistema. Ogni riga rappresenta una **riga d'ordine** (`order_id` + `order_line_id`), con tutti i campi operativi denormalizzati in un'unica struttura.

La scelta della granularità a **riga d'ordine** (anziché per ordine) consente di gestire ordini con più articoli in modo indipendente, mentre la UI può aggregare per ordine quando necessario.

I campi sono organizzati nelle seguenti sezioni logiche:

| Sezione | Campi principali | Sorgente |
|---|---|---|
| Identificazione | `order_id`, `order_line_id`, `data_ordcl`, `semaforo` | ORCL / calcolato |
| Cliente | `ragione_sociale`, `customer_id` | ORCL |
| Magazzino | `date_passaggio_magazzino`, `week_passaggio_ordine` | ORCL / calcolato |
| Produzione | `programmazione_assemblaggio`, `urgente`, `manutenzione`, `tipologia_flag`, `note` | Adhoc |
| Contenuto | `semilavorati_presenti`, `commerciali_presenti` | ORCL / calcolato |
| Impegni | `date_fine_impegno_sl`, `date_fine_impegno_commerciali` | ORCL / Adhoc |
| Commessa | `commessa_id`, `tipologia_spedizione` | ORCL / Adhoc |
| Picking | `date_in_picking`, `date_fine_picking`, `operatore_picking`, `ubicazione_prelevati`, `week_picking` | Badge |
| Lavorazioni | `date_inizio_lavorazione_o_chk`, `date_consuntivo_lavorazione_o_chk` | Badge / ORCL |
| Imballo | `imballato`, `date_imballo`, `week_imballo`, `tipo_imballo`, `status_pronto_attesa_imballo` | Badge / Adhoc |
| Spedizione | `date_spedizione`, `week_spedizione`, `date_consegna`, `spedito_parziale`, `imballi_in_attesa_spedizione` | ORCL / Adhoc |
| Fattura | `anteprima_fattura_data` | ORCL / Adhoc |

**Campi calcolati automaticamente** (aggiornati dal job `recompute_calculated`):
- `week_*`: numero di settimana ISO-8601 derivato dalla data corrispondente
- `imballato`: `true` se `date_imballo` è valorizzata
- `semaforo`: calcolato automaticamente se non impostato manualmente (vedi §6.3)

### 6.2 Tabella audit: `dash_adhoc_audit`

Registra ogni modifica ai campi adhoc effettuata tramite l'interfaccia. Per ogni modifica vengono salvati:
- il nome del campo modificato
- il valore precedente e il nuovo valore
- l'utente che ha effettuato la modifica (`changed_by`)
- il timestamp della modifica

Questo garantisce piena tracciabilità delle modifiche manuali, fondamentale in ambito operativo.

### 6.3 Logica del semaforo

Il semaforo (`V` = Verde, `G` = Giallo, `R` = Rosso) sintetizza visivamente lo stato dell'ordine:

| Colore | Condizione |
|---|---|
| 🟢 Verde | Ordine imballato oppure già spedito |
| 🟡 Giallo | Picking completato ma non ancora imballato |
| 🔴 Rosso | Ordine urgente e non ancora imballato |

Il semaforo può essere **sovrascritto manualmente** da un operatore tramite il pannello di modifica adhoc. In quel caso il valore manuale viene mantenuto e non viene ricalcolato automaticamente fino a reset esplicito.

> **Nota per i responsabili operativi:** la logica del semaforo è parametrica e si trova nel file `backend/app/etl/recompute.py`, funzione `compute_semaforo()`. Può essere adattata alle esigenze specifiche del reparto senza modificare il resto del sistema.

### 6.4 Tabella log: `dash_sync_log`

Ogni esecuzione di un job ETL viene registrata con: nome job, timestamp inizio/fine, stato (`running` / `ok` / `error`), numero di righe elaborate e, in caso di errore, il messaggio di eccezione. Questo permette di monitorare la salute del sistema di sincronizzazione direttamente dall'endpoint `/api/sync/status`.

---

## 7. Sorgenti dati e integrazione

### 7.1 Oracle — ORDCL

Oracle è la sorgente primaria per tutti i dati anagrafici e le date ufficiali dell'ordine. La connessione avviene tramite la libreria `oracledb` in **thin mode**, che non richiede l'installazione di Oracle Instant Client sul server.

Per configurare la connessione, impostare nel file `.env`:

```env
ORCL_DSN=host:porta/service_name
ORCL_USER=utente_oracle
ORCL_PASSWORD=password_oracle
```

La query di estrazione si trova in `backend/app/etl/connectors.py`, metodo `OracleConnector.fetch_order_lines()`. Questa query è attualmente un **placeholder** che illustra la struttura attesa: va adattata alle tabelle e alle colonne reali presenti nello schema ORDCL aziendale.

Il job di sincronizzazione lavora in modalità **delta**: ad ogni esecuzione estrae solo i record modificati dall'ultimo sync riuscito, riducendo il carico su Oracle.

### 7.2 Sistema Badge

Il sistema Badge registra gli eventi operativi degli operatori (inizio picking, fine picking, inizio lavorazione, ecc.). L'integrazione è progettata per essere **flessibile**: la classe `BadgeConnector` espone un unico metodo `get_events()` che può essere implementato in diversi modi a seconda di come il sistema Badge rende disponibili i dati:

- Query diretta al database del Badge
- Chiamata a un'API REST
- Lettura di file di log o CSV
- Polling di una coda di messaggi

Per attivare il Badge, impostare `BADGE_ENABLED=true` nel `.env` e implementare il metodo `get_events()` in `connectors.py`.

Gli eventi Badge riconosciuti dal sistema sono:

| Tipo evento | Campo aggiornato |
|---|---|
| `picking_start` | `date_in_picking`, `operatore_picking` |
| `picking_end` | `date_fine_picking`, `ubicazione_prelevati` |
| `lavorazione_start` | `date_inizio_lavorazione_o_chk` |
| `lavorazione_end` | `date_consuntivo_lavorazione_o_chk` |
| `imballo` | `date_imballo`, `imballato` |

### 7.3 Campi Adhoc

I campi adhoc sono quelli che non esistono in nessuna sorgente automatica e vengono inseriti o aggiornati manualmente dagli operatori tramite la dashboard. Includono flag operativi (`urgente`, `manutenzione`, `programmazione_assemblaggio`), note libere, tipo di imballo, incoterm di spedizione e semaforo manuale.

Ogni modifica adhoc viene tracciata nella tabella `dash_adhoc_audit` con utente e timestamp.

---

## 8. ETL e sincronizzazione

### 8.1 Architettura dello scheduler

Lo scheduler è integrato nel processo FastAPI tramite il meccanismo `lifespan` (introdotto in FastAPI 0.93). Questo significa che i job partono automaticamente all'avvio del container e si fermano alla chiusura, senza processi separati da gestire.

```
FastAPI startup
      │
      ▼
APScheduler.start()
      │
      ├── sync_orcl         ogni 10 minuti
      ├── sync_badge         ogni 5 minuti
      └── recompute_calculated  ogni 10 minuti
```

Ogni job è configurato con `max_instances=1` per evitare esecuzioni sovrapposte nel caso in cui un job impieghi più tempo del previsto.

### 8.2 Job: `sync_orcl` (ogni 10 minuti)

Estrae le righe ordine da Oracle e le inserisce o aggiorna in `dash_order_status`. L'operazione di upsert è gestita in modo diverso a seconda del database:

- **PostgreSQL:** usa `INSERT ... ON CONFLICT DO UPDATE` (sintassi nativa ed efficiente)
- **SQL Server:** usa il pattern select-then-insert/update (poiché SQL Server non supporta `ON CONFLICT` ma il codice può essere esteso con `MERGE`)

### 8.3 Job: `sync_badge` (ogni 5 minuti)

Legge gli eventi Badge successivi all'ultimo sync riuscito e aggiorna i campi corrispondenti in `dash_order_status`. Il sistema è estensibile: per aggiungere un nuovo tipo di evento è sufficiente decorare una funzione con `@_event("nome_evento")` in `sync_badge.py`.

### 8.4 Job: `recompute_calculated` (ogni 10 minuti)

Ricalcola tutti i campi derivati che dipendono da altri campi già presenti nella tabella:
- numeri di settimana ISO (`week_*`)
- flag `imballato`
- semaforo automatico (solo se non impostato manualmente)

### 8.5 Monitoraggio e forzatura manuale

Lo stato dei job è consultabile in tempo reale tramite l'endpoint REST:

```
GET /api/sync/status
```

È possibile forzare l'esecuzione immediata di un job (utile dopo una modifica alla query Oracle o per un primo popolamento) tramite:

```
POST /api/sync/run/sync_orcl
POST /api/sync/run/sync_badge
POST /api/sync/run/recompute_calculated
```

---

## 9. API REST

La documentazione interattiva completa (Swagger UI) è disponibile all'indirizzo `http://localhost:8000/docs` una volta avviato il backend.

### Endpoint principali

#### `GET /api/orders/status`
Restituisce la lista paginata delle righe ordine con supporto a filtri e ordinamento.

Parametri di filtro disponibili:

| Parametro | Tipo | Descrizione |
|---|---|---|
| `order_id` | string | Ricerca parziale (LIKE) sul numero ordine |
| `customer_id` | string | Ricerca parziale sul codice cliente |
| `ragione_sociale` | string | Ricerca parziale sulla ragione sociale |
| `commessa_id` | string | Ricerca parziale sulla commessa |
| `semaforo` | V / G / R | Filtro esatto sul semaforo |
| `urgente` | bool | Filtra ordini urgenti |
| `manutenzione` | bool | Filtra ordini di manutenzione |
| `programmazione_assemblaggio` | bool | Filtra per programmazione assemblaggio |
| `status_pronto_attesa_imballo` | bool | Filtra ordini pronti in attesa imballo |
| `imballi_in_attesa_spedizione` | bool | Filtra imballi in attesa spedizione |
| `spedito_parziale` | bool | Filtra spedizioni parziali |
| `date_passaggio_magazzino_from` | date | Data passaggio magazzino da |
| `date_passaggio_magazzino_to` | date | Data passaggio magazzino a |
| `date_spedizione_from` | date | Data spedizione da |
| `date_spedizione_to` | date | Data spedizione a |
| `page` | int | Numero di pagina (default: 1) |
| `page_size` | int | Righe per pagina (default: 50, max: 200) |
| `sort_by` | string | Campo su cui ordinare |
| `sort_dir` | asc / desc | Direzione ordinamento |

#### `GET /api/orders/status/{order_id}/{order_line_id}`
Restituisce il dettaglio completo di una riga ordine, incluso lo storico completo delle modifiche adhoc (`audit_log`).

#### `POST /api/orders/status/{order_id}/{order_line_id}/adhoc`
Aggiorna i campi adhoc di una riga ordine. Il campo `changed_by` è obbligatorio e viene registrato nell'audit. Solo i campi presenti nel body vengono aggiornati; i campi assenti non vengono toccati.

---

## 10. Frontend — Dashboard

### 10.1 Layout generale

L'interfaccia è organizzata in tre aree principali:

1. **Barra dei filtri** (in alto): permette di filtrare gli ordini per testo, semaforo, flag booleani e range di date. I filtri avanzati sono nascosti di default e si espandono con un click.

2. **Tabella principale** (al centro): visualizza tutte le righe ordine filtrate, con colonne raggruppate per sezione (Identificazione, Cliente, Magazzino, Picking, ecc.). Le colonne `semaforo`, `ordine` e `riga` sono fisse a sinistra per facilitare la lettura scorrendo orizzontalmente.

3. **Drawer laterale** (si apre cliccando una riga): mostra il dettaglio completo dell'ordine selezionato con tre blocchi:
   - *Anagrafica*: dati identificativi, cliente, commessa, impegni e note
   - *Timeline operativa*: cronologia visiva delle fasi (magazzino → picking → lavorazioni → imballo → spedizione → fattura) con date e dettagli per ogni passo completato
   - *Storico modifiche*: tabella con tutte le modifiche adhoc registrate (campo, valore prima/dopo, operatore, timestamp)

### 10.2 Convenzioni visive

- **Semaforo**: pallino colorato (🟢 verde, 🟡 giallo, 🔴 rosso)
- **Righe urgenti**: sfondo rosso chiaro per tutta la riga
- **Campi booleani**: icona ✓ verde se `true`, icona ✗ grigia se `false`
- **Date**: formato `GG/MM/AA` per le date, `GG/MM/AA HH:mm` per i datetime
- **Valori assenti**: visualizzati come `—`

### 10.3 Modifica dei campi adhoc

Il pulsante **"Modifica"** nel drawer apre un modal che permette di modificare tutti i campi adhoc dell'ordine selezionato. Il campo **"Modificato da"** è obbligatorio: l'operatore deve inserire il proprio nome prima di poter salvare. Ogni salvataggio genera uno o più record di audit.

---

## 11. Sicurezza e audit

### 11.1 Audit delle modifiche

Ogni modifica ai campi adhoc è tracciata in modo permanente nella tabella `dash_adhoc_audit`. Non è possibile modificare un campo adhoc senza che la modifica venga registrata. Il log include:
- quale campo è stato modificato
- il valore precedente e il nuovo valore
- chi ha effettuato la modifica (`changed_by`)
- quando è avvenuta la modifica

### 11.2 Validazioni

L'API effettua validazioni di dominio sui valori ammessi:
- `semaforo`: accetta solo i valori `V`, `G`, `R`
- `tipo_imballo`: accetta solo i valori `Bancale+scatola`, `Solo scatola`, `Cassa`, `Montato c-cliente`
- `changed_by`: obbligatorio, minimo 1 carattere

### 11.3 Ruoli (da implementare)

Lo spec prevede tre livelli di accesso che potranno essere implementati in una versione futura:

| Ruolo | Permessi |
|---|---|
| `viewer` | Solo lettura della dashboard |
| `editor_adhoc` | Lettura + modifica campi adhoc |
| `admin` | Gestione configurazione sync + accesso completo audit |

---

## 12. Avvio del progetto

### Prerequisiti

- Docker Desktop (o Docker Engine + Compose) installato sulla macchina
- Accesso di rete ai sistemi Oracle e Badge (per i dati reali)

### Primo avvio

```bash
# 1. Clonare il repository (o navigare nella cartella)
cd Dashboard_magazzino_pv

# 2. Copiare il template variabili d'ambiente
cp .env.example .env
# Editare .env con i valori reali (DB, Oracle, Badge)

# 3. Avviare tutti i servizi
docker compose up --build

# 4. Aprire il browser
# Frontend:  http://localhost:3000
# API docs:  http://localhost:8000/docs
# Sync status: http://localhost:8000/api/sync/status
```

### Comandi utili

```bash
# Avviare in background
docker compose up -d --build

# Vedere i log del backend
docker compose logs -f backend

# Fermare tutti i servizi
docker compose down

# Fermare e cancellare i volumi (attenzione: cancella il DB)
docker compose down -v

# Forzare un sync immediato da Oracle
curl -X POST http://localhost:8000/api/sync/run/sync_orcl

# Consultare lo stato dei job ETL
curl http://localhost:8000/api/sync/status
```

---

## 13. Deploy su Nutanix

Il progetto è progettato per girare su **Nutanix AHV** tramite Docker e Docker Compose, senza requisiti Kubernetes.

### Procedura di deploy su VM Nutanix

1. **Provisioning VM**: creare una VM Linux (consigliato: Ubuntu 22.04 LTS o Rocky Linux 9) su AHV con almeno 4 vCPU e 8 GB RAM.

2. **Installazione Docker**:
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```

3. **Copia del progetto sulla VM** (tramite SCP o clone Git):
```bash
scp -r Dashboard_magazzino_pv user@vm-ip:/opt/dashboard-magazzino/
```

4. **Configurazione `.env`** con i valori di produzione (DATABASE_URL con SQL Server, credenziali Oracle, Badge abilitato).

5. **Avvio**:
```bash
cd /opt/dashboard-magazzino
docker compose up -d
```

6. **Accesso**: configurare un reverse proxy (Nginx o HAProxy) sulla VM o su un load balancer Nutanix per esporre la porta 3000 su un URL aziendale.

### Note per ambienti con proxy

Se la VM Nutanix è dietro un proxy aziendale, aggiungere al `docker-compose.yml` le variabili:
```yaml
environment:
  - HTTP_PROXY=http://proxy.azienda.it:8080
  - HTTPS_PROXY=http://proxy.azienda.it:8080
  - NO_PROXY=localhost,db
```

---

## 14. Migrazione a SQL Server

Il sistema è progettato per supportare SQL Server in produzione con una modifica minima alla configurazione. SQLAlchemy astrae le differenze tra i due database: lo stesso codice Python funziona su entrambi.

### Passaggi per attivare SQL Server

1. **Installare ODBC Driver 17 per SQL Server** sulla VM di produzione:
```bash
# Su Ubuntu
curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add -
curl https://packages.microsoft.com/config/ubuntu/22.04/prod.list > /etc/apt/sources.list.d/mssql-release.list
apt-get update
ACCEPT_EULA=Y apt-get install -y msodbcsql17
```

2. **Aggiornare il `DATABASE_URL` nel `.env`**:
```env
DATABASE_URL=mssql+pyodbc://utente:password@server:1433/dash_db?driver=ODBC+Driver+17+for+SQL+Server
```

3. **Riavviare il backend**: le tabelle vengono create automaticamente tramite `Base.metadata.create_all()`.

### Limitazioni da tenere presenti

- L'upsert in `sync_orcl.py` usa due strategie diverse: `INSERT ... ON CONFLICT` per PostgreSQL e select-then-update per SQL Server. Entrambe sono già implementate e vengono selezionate automaticamente in base al `DATABASE_URL`.
- SQL Server non supporta il tipo `BOOLEAN` nativo: SQLAlchemy lo mappa automaticamente su `BIT`.
- I tipi `Text` vengono mappati su `NVARCHAR(MAX)` su SQL Server.

---

## 15. Roadmap e sviluppi futuri

Le seguenti funzionalità sono previste per versioni successive e non sono ancora implementate:

| Funzionalità | Priorità | Note |
|---|---|---|
| Autenticazione utenti (JWT / SSO aziendale) | Alta | Necessaria per il tracciamento adhoc per utente reale |
| Ruoli e permessi (`viewer`, `editor_adhoc`, `admin`) | Alta | Dipende dall'autenticazione |
| Implementazione connettore Badge reale | Alta | Dipende dall'interfaccia del sistema Badge aziendale |
| Adattamento query Oracle alle tabelle ORDCL reali | Alta | Richiede accesso allo schema Oracle |
| Auto-refresh della tabella ogni N minuti | Media | Configurabile dall'utente |
| Export Excel / CSV della lista filtrata | Media | Utile per report operativi |
| Vista Kanban per fase operativa | Bassa | Alternativa visiva alla tabella |
| Notifiche (email / Teams) per ordini critici | Bassa | Richiede configurazione SMTP o webhook |
| Alembic migrations per gestione schema DB | Media | Necessario per aggiornamenti in produzione senza perdita dati |

---

## 16. Glossario

| Termine | Significato |
|---|---|
| **ORDCL** | Sistema gestionale Oracle utilizzato per la gestione degli ordini |
| **Badge** | Sistema di rilevazione presenze e attività degli operatori di magazzino |
| **Adhoc** | Campi compilati manualmente dagli operatori direttamente nella dashboard |
| **Picking** | Attività di prelievo della merce dal magazzino per l'evasione dell'ordine |
| **Semilavorato** | Articolo che richiede lavorazione prima della spedizione |
| **Commerciale** | Articolo acquistato e rivenduto senza lavorazione |
| **Commessa** | Codice che identifica il progetto/macchina per cui è stato emesso il ricambio |
| **Incoterm** | Termine commerciale internazionale che definisce le responsabilità di spedizione |
| **Upsert** | Operazione di inserimento o aggiornamento condizionale (INSERT se non esiste, UPDATE se esiste) |
| **Delta sync** | Strategia di sincronizzazione che estrae solo i dati modificati dall'ultimo sync |
| **ISO week** | Numero di settimana secondo lo standard ISO-8601 (la settimana inizia il lunedì) |
| **AHV** | Hypervisor nativo della piattaforma Nutanix |
| **ORM** | Object-Relational Mapper — libreria che traduce oggetti Python in query SQL |
