# BOE source API notes

## Selected first source

Use the official BOE open-data API's daily-summary endpoint:

```text
GET https://www.boe.es/datosabiertos/api/boe/sumario/{fecha}
```

- `fecha` is the publication date in `YYYYMMDD` format.
- The API documentation lists JSON and XML response formats.
- A request for `20261202` with `Accept: application/json` returned HTTP 200 and a JSON response during initial source validation.
- The response contains BOE publication metadata and a daily summary with entries. The adapter must be built against representative fixtures and defensive parsing, not assumptions about one response.

Official documentation: [BOE Open Data API](https://www.boe.es/datosabiertos/api/api.php). The API also provides a technical PDF for the daily BOE summary and an XSD schema linked from that page.

## Reuse and attribution

Review the current [BOE reuse conditions](https://www.boe.es/informacion/aviso_legal/index.php#reutilizacion) before implementation and again before deployment. They require source attribution, prohibit implying official BOE endorsement, and require changes/adaptations to be identified. For a transformed dataset, use the attribution wording:

> Basado en datos de la Agencia Estatal Boletín Oficial del Estado.

Preserve source identifiers and publication/update metadata. If the project later ingests documents containing personal data, assess privacy obligations before storing or displaying them. This project is not an official BOE product.

## Implementation safeguards

- Send `Accept: application/json`; handle non-200 responses, malformed JSON, and missing publication dates.
- Use bounded timeouts, low request rates, exponential backoff for transient errors, and a user-agent that identifies the application.
- Store source URL, publication date, retrieval timestamp, and original source identifier with each normalized record.
- Keep a small, attributed fixture for tests; avoid checking in large raw document collections.
- Do not ingest full consolidated legal texts in the initial milestone; start with daily-summary metadata and expand only after schema and privacy review.
