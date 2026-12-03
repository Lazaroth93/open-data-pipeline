# Open Data Pipeline

An event-driven pipeline for collecting and normalizing public data from Spain's BOE (Boletín Oficial del Estado). The API will accept processing jobs, return a job ID immediately, and use Pub/Sub to trigger a Python worker. The worker will persist normalized records and expose job status through the API.

**Status:** Stage 1 — public repository, architecture, and official BOE daily-summary API validated. Application implementation is next; no hosted service or runnable application yet.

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
| Ingestion API | NestJS, TypeScript, REST, Prisma |
| Worker | Python, HTTP client, validation/normalization |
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

## Implementation plan

1. **Completed — source validated:** BOE daily-summary API, date-based endpoint and JSON response; see [source notes](docs/source-api.md). Respect the official reuse conditions and use conservative request rates.
2. **Define the contract:** job states, idempotency behavior, event schema, and API responses.
3. **Build the local vertical slice:** NestJS API + PostgreSQL + Pub/Sub emulator + Python worker with one source adapter.
4. **Test failure cases:** duplicate submissions, malformed source records, transient errors, retry exhaustion, dead-letter handling.
5. **Deploy to GCP:** Cloud Run services, Pub/Sub topics/subscriptions, service accounts, CI/CD, logs and cost limits.

## Tests and verification

There is no application code or runnable command in this initial stage. Each milestone will add tested setup/run commands and automated tests. The project will not claim deployment until a working demo exists.

## Limitations

- The endpoint is validated, but its schema has not yet been implemented against committed fixtures.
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
