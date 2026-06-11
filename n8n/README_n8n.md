# NZ Mobile Plan Tracker — n8n Edition

A no-code/low-code reimplementation of the original Python plan tracker, rebuilt as an
n8n workflow. It scrapes mobile plan pricing from three New Zealand providers on a daily
schedule, stores each run as a historical snapshot, and logs any failures to a central
error table.

This version was built as a follow-up challenge to the original Python project
([github.com/teddy1228/nz-plan-tracker](https://github.com/teddy1228/nz-plan-tracker)),
with a focus on addressing two pieces of review feedback and demonstrating the same
logic inside a visual automation platform.

---

## What it does

Every day at 08:00, the workflow:

1. Fetches current mobile plans from One NZ, 2degrees, and Skinny.
2. Normalises each provider's data into a common shape (`provider`, `name`, `data`, `price`).
3. Inserts every plan as a new row in a `plan_snapshots` table (insert-only, so price
   history accumulates over time).
4. If any node fails, a separate error workflow records the failure in an `error_log` table.

A manual trigger is kept alongside the schedule so the workflow can still be run on demand
for testing.

---

## Architecture

```
Schedule Trigger (8am)  ─┐
                         ├─→  One NZ chain     (JSON API)
Manual Trigger          ─┤    2degrees chain   (JSON API + dynamic endpoint + filter)
                         └─→  Skinny chain     (HTML parse + regex)
                                    │
                                    ▼
                            plan_snapshots  (insert-only history)

   any node fails ──→  Error Trigger  ──→  error_log
```

Each provider is handled by its own parallel chain because each one exposes its data
differently. That difference is the most interesting part of the project, so it is
described below.

---

## Three providers, three scraping strategies

The core lesson of this project is that "scraping" is not one technique. Each provider
required a different approach, mirroring the original Python version (where Skinny used
BeautifulSoup while the other two used plain JSON requests).

### One NZ — clean JSON API

One NZ exposes a public catalogue endpoint that returns structured JSON:

```
GET https://api.public.one.nz/vf/public/ecomm-browse-plan-rest/api/v2/catalogue/plans/mobile
```

The plans live in a `data` array. The chain is:

```
ONE NZ → Split one nz → Clean Onenz → Save Onenz
```

`Split Out` expands the `data` array into one item per plan, then a Code node maps the
relevant fields (`plan_title`, `plan_subtitle`, `pricing.base_price_including_gst`) into
the common shape. The simplest of the three.

### 2degrees — JSON API with a dynamic endpoint

2degrees also returns JSON, but this chain specifically addresses **review feedback: do
not hardcode product IDs.**

The original Python version called a per-product endpoint with a hardcoded `product_id`,
which is brittle — if a product is added or removed, the list goes stale. This version
calls the list endpoint instead, which returns all current plans with no IDs baked in:

```
GET https://api.2degrees.nz/ecommerce/v1/plans
```

The chain is:

```
2 degrees → Split 2degrees → Clean 2degrees → Save 2degrees
```

The list returns every plan including business plans and add-ons, so the Code node
filters down to the relevant set:

- skips anything where `segment` is not `consumer`
- skips Sidekick add-ons (not standalone plans)

Pricing comes back as a string (`itemRRPAmount`), so it is converted with `Number()`
before storage.

### Skinny — no API, HTML parsing + regex

Skinny (Spark's prepay brand) has **no JSON API**. The plans are rendered server-side as
HTML, so the data has to be parsed out of the markup — exactly what BeautifulSoup did in
the Python version. In n8n this is the HTML node's job.

```
Skinny → HTML → Split Skinny → Clean Skinny → Save Skinny
```

- **Skinny** downloads the raw HTML of the pricing page.
- **HTML** uses the HTML node with a CSS selector (`.combo_block`,
  Return Array enabled) to extract the text of every plan block — the n8n equivalent of
  `soup.select(".combo_block")`.
- **Split Skinny** expands that array into one item per block.
- **Clean Skinny** uses regex to pull the figures out of each block's messy text:
  - price: `/\$(\d+)4-week/` captures the number between `$` and `4-week`
  - data allowance: `/^([A-Za-z0-9.]+)(?:Rollover |Endless )?Data/m` captures the leading
    data figure (e.g. `250MB`, `1.5GB`, `Endless`)
  - only `4-week` plans are kept, which excludes the 7-day and yearly plans automatically

This was the only provider that required text parsing, and it is the strongest talking
point: when there is no API, you fall back to parsing HTML, and the messier the source the
more the cleaning logic matters.

---

## Storage: Data Tables

Two n8n Data Tables are used instead of an external database.

**`plan_snapshots`** — columns: `provider`, `name`, `data`, `price`, plus the
auto-generated `id` / `createdAt` / `updatedAt`. Rows are **insert-only**: every run adds
a fresh set of rows rather than updating existing ones. `createdAt` therefore acts as the
snapshot timestamp, and price history builds up naturally over time. This mirrors the
`plan_snapshots` table in the SQLite version.

**`error_log`** — columns: `provider`, `error_message`. Populated by the error workflow.

---

## Error handling

This addresses **review feedback: don't fail silently.** The original version skipped
failures without retrying or recording them.

Two layers:

1. **Retry on each HTTP request.** Every fetch node is set to retry on failure
   (3 attempts, 1s wait), which absorbs transient network blips.

2. **Centralised error logging.** Rather than wiring error handling into every chain, a
   single separate workflow (`On Workflow Error → Build Error Record → Save to Error Log`)
   is registered as this workflow's error handler. If *any* node in *any* chain fails after
   its retries, this one workflow captures which node failed and the error message, and
   writes a row to `error_log`. One place to maintain, every failure recorded — a DRY
   approach to error handling. The error workflow chain is
   `Error Trigger → Code in JavaScript → Insert row`.

   Note: an error workflow only fires on **production executions** (i.e. when the schedule
   triggers it), not on manual test runs. This is by design in n8n.

---

## Scheduling

A Schedule Trigger runs the workflow once per day at 08:00. A Manual Trigger is kept
connected in parallel so the workflow can still be executed on demand during testing,
without removing the automated schedule.

Daily was chosen deliberately: plan pricing changes infrequently, so a daily snapshot is
enough to build a meaningful history while being respectful of the providers' servers
(no unnecessary repeated requests).

---

## Mapping back to the Python version

| Concern            | Python version            | n8n version                          |
|--------------------|---------------------------|--------------------------------------|
| One NZ / 2degrees  | `requests` + JSON parsing | HTTP Request + Split Out + Code      |
| Skinny             | `requests` + BeautifulSoup| HTTP Request + HTML node + regex     |
| Storage            | SQLite `plan_snapshots`   | Data Table `plan_snapshots`          |
| Scheduling         | (manual / cron)           | Schedule Trigger                     |
| Error handling     | (basic / silent skip)     | Retry + centralised error workflow   |

The logic is identical; only the tooling changed. The two pieces of review feedback —
dynamic 2degrees endpoint and non-silent error handling — are both implemented here.
