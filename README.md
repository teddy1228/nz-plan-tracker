# NZ Mobile Plan Tracker

A tool that scrapes, stores, and visualizes mobile plan pricing from New Zealand's
major carriers (2degrees, One NZ, and Skinny). It collects plan data on a scheduled
basis, keeps a full price history, and exposes the data through both a REST API and
a web dashboard.

## Features

- Scrapes plan data (price, data allowance, billing period) from three providers.
- Stores every scrape as a timestamped snapshot, so price changes over time are preserved.
- REST API for programmatic access (`/plans`, `/compare`) with auto-generated docs (`/docs`).
- Web dashboard with per-provider statistics, plan tables, and a price-history chart.
- Scheduled scraping so data refreshes automatically without manual runs.

## Architecture

The project is organized into clear layers, each with a single responsibility:

scrapers/        Data collection (one module per provider)
twodegrees.py    Calls 2degrees product API per plan ID
onenz.py         Calls One NZ catalogue API (all plans in one call)
skinny.py        Parses Skinny's server-rendered HTML
database.py      Storage layer (SQLite): init, save, query
main.py          Orchestrator: runs all scrapers and saves in one batch
scheduler.py     Runs the orchestrator on a schedule
api.py           FastAPI app: REST endpoints + HTML dashboard
view_data.py     Small CLI helper to inspect stored records
data/plans.db    SQLite database file (auto-created)
## Why each technology

- **Python + requests + BeautifulSoup**: lightweight, standard tooling for HTTP and HTML parsing.
- **SQLite**: zero-config, single-file, built into Python. Ideal for this scale and easy to
  demo or move. Can migrate to PostgreSQL if data volume or concurrency grows.
- **FastAPI + Uvicorn**: minimal code to serve both a JSON API and an HTML dashboard, with
  automatic OpenAPI documentation at `/docs`.
- **schedule**: simple, cross-platform in-app scheduling for the demo. In production, an OS-level
  cron job or a container scheduler would be preferred so the scrape process runs and exits
  rather than staying resident.

## Scraping approach

Each provider needed a different strategy, which is the core engineering story of this project:

- **2degrees**: the plan cards are server-rendered shells, but prices load via client-side API
  calls. Rather than render JavaScript, I located the underlying product API
  (`/ecommerce/v1/plans/{id}`) and fetch clean structured JSON per plan ID.
- **One NZ**: similar dynamic loading. I found a single catalogue API that returns all plans at
  once as JSON, which is the cleanest source available.
- **Skinny**: prices are present in the server-rendered HTML, so I parse it with BeautifulSoup,
  anchoring on semantic class names rather than auto-generated hashed ones.

I prioritized semantic data attributes and underlying APIs over fragile hashed CSS classes,
so the scrapers are less likely to break when the sites update their styling.

## Data handling

Real-world API data is messy: units differ between providers (2degrees returns data in MB,
One NZ and Skinny use strings like "6GB"), some fields are missing, and special values like
"Unlimited" appear in numeric fields. The storage layer keeps the original raw values, and
normalization is left to the presentation layer, so no information is lost.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install requests beautifulsoup4 fastapi uvicorn schedule
```

## Usage

Run a one-off scrape of all providers:

```bash
python3 main.py
```

Inspect stored records from the command line:

```bash
python3 view_data.py
```

Start the API and dashboard:

```bash
uvicorn api:app --reload
```

Then open:
- Dashboard: http://127.0.0.1:8000/dashboard
- API docs: http://127.0.0.1:8000/docs
- Raw data: http://127.0.0.1:8000/plans

Run scheduled scraping:

```bash
python3 scheduler.py
```

## API endpoints

- `GET /plans` — all stored snapshots, newest first.
- `GET /compare` — the latest snapshot for each plan, for side-by-side comparison.
- `GET /dashboard` — the web UI.
- `GET /docs` — interactive API documentation.

## Design trade-offs

- Prices are compared at face value. Providers bill on different cycles (monthly vs 4-weekly
  vs weekly), so a future improvement would normalize everything to an estimated monthly price.
- Spark was assessed but uses a Radware bot-management layer that blocks simple requests.
  I chose to deliver three working providers and a complete system rather than spend the time
  budget defeating one site's anti-bot protection. This was a deliberate scope decision.

## Possible future improvements

- Normalize billing periods and data units for fairer comparison.
- Add Spark via a headless browser (Playwright) if its data is required.
- Classify add-on products (e.g. watch/data add-ons) separately from main plans.
- Add alerting when a tracked price changes.
- Move scheduling to cron or a container scheduler for production.
