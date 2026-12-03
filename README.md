# Open Data Pipeline

An event-driven pipeline for collecting and normalizing public data from Spain's BOE (Boletín Oficial del Estado). The API will accept processing jobs, return a job ID immediately, and use Pub/Sub to trigger a Python worker. The worker will persist normalized records and expose job status through the API.

**Status:** Stage 2 — runnable Python BOE source adapter with a minimized upstream response fixture and offline tests. The API, database, queue, and worker are not implemented; no hosted service exists.

## Why this project

Public-data ingestion is a practical way to demonstrate API design, data collection, asynchronous processing, retries, idempotency, SQL persistence, and cloud deployment together. The first source is the official [BOE daily-summary API](https://www.boe.es/datosabiertos/api/api.php), which supports JSON and XML responses by publication date.

## My contribution

Personal project by [Andrés Lázaro](https://github.com/Lazaroth93).

## Planned workflow

```mermaid
sequenceDiagram
    actor Client
    participant API as NestJS REST API
    participant DB as PostgreSQL
    participant Queue as Google Pub/Sub
    participant Worker as Python worker on Cloud Run
    participant Source as BOE public data

    Client->>API: POST /v1/jobs (source/date range)
    API->>DB: Save job + idempotency key (queued)
    API->>Queue: Publish job event
    API-->>Client: 202 Accepted + job ID
    Queue->>Worker: Deliver event
    Worker->>Source: GET BOE daily summary (YYYYMMDD)
    Worker->>DB: Save normalized records + job status
    Client->>API: GET /v1/jobs/{id}
    API-->>Client: Job state and result summary
```

## Planned stack

| Component | Technologies |
|---|---|
| Ingestion API | NestJS, TypeScript, REST, Prisma *(planned)* |
| Worker | Python, BOE adapter, validation/normalization |
| Persistence | PostgreSQL |
| Queue and deployment | Google Cloud Pub/Sub, Cloud Run |
| Local development | Docker Compose, Pub/Sub emulator |

## Reliability and security goals

- `POST /v1/jobs` returns `202 Accepted`; clients poll a status endpoint rather than waiting for ingestion.
- Idempotency key and source-record identity prevent duplicate jobs and duplicate data.
- Worker acknowledges only after processing has safely completed; retryable failures are retried.
- Configure bounded retries and a dead-letter topic; expose failed-job details without leaking secrets.
- Use least-privilege service accounts and environment/secret-manager configuration.
- Keep sample fixtures synthetic or clearly licensed; never commit credentials or personal data.

The committed BOE fixture is a minimized excerpt of the official response for 2026-12-02, retained to test the adapter offline. It includes public metadata and one entry, not a bulk copy of the daily bulletin. See [source notes](docs/source-api.md).

## Implementation plan

1. **Completed — source validated:** BOE daily-summary API and reuse notes documented.
2. **Completed — adapter prototype:** parse and normalize publication metadata and entries; test fixtures, date validation, single/list schema variants, and HTTP error mapping.
3. **Next — job API and persistence:** define API contracts and add PostgreSQL-backed job/record persistence with idempotent upserts.
4. **Then — asynchronous worker:** connect Pub/Sub, retry/dead-letter behavior, and end-to-end local tests.
5. **Later — deployment:** Cloud Run, service accounts, CI/CD, observability, and cost controls.

## Tests and verification

Requires Python 3.11 or newer. From the repository root:

```bash
python -m venv .venv
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install development tools and run offline checks:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check --no-cache .
```

The unit tests use the checked-in fixture and do not call the public BOE API. The adapter can be tried manually with:

```python
from datetime import date
from open_data_pipeline.boe import BoeClient

summary = BoeClient().get_daily_summary(date(2026, 12, 2))
print(summary.publication, len(summary.records))
```

## Limitations

- The adapter currently normalizes daily-summary metadata and entry titles/identifiers; it does not fetch or archive full BOE legal texts.
- The fixture covers a representative nested response, not every publication type or schema variation.
- BOE response schema and reuse conditions may change; preserve provenance and validate upstream responses.
- No production data has been collected or processed yet.
- Cloud deployment can incur costs; local development will use emulators and Docker where possible.

## References

- [BOE open-data API documentation](https://www.boe.es/datosabiertos/api/api.php)
- [BOE reuse conditions](https://www.boe.es/informacion/aviso_legal/index.php#reutilizacion)
- [Google Cloud Run + Pub/Sub Python sample](https://github.com/GoogleCloudPlatform/python-docs-samples/tree/main/run/pubsub)
- [FastAPI + Cloud Run + Pub/Sub example](https://github.com/TobKed/fastapi_cloudrun_pubsub) — architectural reference only; not copied and not treated as production-ready.
- [Cloud Run Pub/Sub pull worker example](https://github.com/GoogleCloudPlatform/cloud-run-pubsub-pull) — advanced scaling reference.

## License

MIT. See [LICENSE](LICENSE).
