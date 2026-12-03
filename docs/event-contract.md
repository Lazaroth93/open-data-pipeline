# Event contract (draft)

This is the initial design contract, not an implemented schema. Revise it after implementing and testing the BOE adapter, before wiring the queue.

## Job submission

`POST /v1/jobs` accepts a source identifier, optional date range, and an `Idempotency-Key` header. The API validates the request, persists a `queued` job, publishes an event, and returns `202 Accepted` with a job ID.

## Pub/Sub event (draft)

```json
{
  "schema_version": 1,
  "job_id": "uuid",
  "source": "boe-daily-summary",
  "range": {
    "from": "YYYY-MM-DD",
    "to": "YYYY-MM-DD"
  },
  "requested_at": "RFC3339 timestamp",
  "idempotency_key": "opaque client-provided key"
}
```

The event contains identifiers and parameters, not secrets or complete source documents. The worker must be safe to receive the same event more than once.

## Planned job states

`queued → running → succeeded | failed`

Retryable errors are retried by the delivery mechanism. After the configured retry limit, the event is routed to a dead-letter topic and the job records a safe error category for inspection.

## Invariants to test

- Repeating the same idempotency key does not create duplicate jobs.
- Re-delivery of an event does not duplicate normalized source records.
- Invalid events fail validation and do not corrupt job state.
- The worker acknowledges only after the result and final state are persisted.
- Error responses and logs do not include credentials or sensitive payloads.
