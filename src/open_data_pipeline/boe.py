"""Small, dependency-free adapter for the BOE daily-summary Open Data API."""

import json
from dataclasses import dataclass
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class BoeSourceError(Exception):
    """Base error for upstream BOE API and response problems."""


class BoeNotFoundError(BoeSourceError):
    """The BOE has no daily summary for the requested date."""


class BoeUpstreamError(BoeSourceError):
    """The BOE API could not be reached or returned an unsuccessful response."""


class BoeResponseError(BoeSourceError):
    """The BOE response did not match the expected minimum structure."""


@dataclass(frozen=True)
class BoeRecord:
    identifier: str
    control: str | None
    title: str
    publication_date: date
    section_code: str | None
    section_name: str | None
    department_code: str | None
    department_name: str | None
    heading: str | None
    source_url: str


@dataclass(frozen=True)
class BoeDailySummary:
    publication_date: date
    publication: str
    records: tuple[BoeRecord, ...]


def _as_list(value: object) -> list[dict]:
    """The BOE schema may encode a repeated item as either one object or a list."""
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [entry for entry in value if isinstance(entry, dict)]
    return []


def _required_text(mapping: dict, key: str, context: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BoeResponseError(f"BOE response is missing {context}.{key}.")
    return value.strip()


def parse_daily_summary(payload: object, requested_date: date) -> BoeDailySummary:
    """Normalize BOE's nested summary while preserving its upstream identifiers."""
    if not isinstance(payload, dict):
        raise BoeResponseError("BOE response root must be an object.")

    status = payload.get("status")
    if isinstance(status, dict) and str(status.get("code")) == "404":
        raise BoeNotFoundError(f"No BOE daily summary for {requested_date:%Y%m%d}.")
    if isinstance(status, dict) and status.get("code") not in (None, "200", 200):
        raise BoeUpstreamError(f"BOE API returned status {status.get('code')}.")

    try:
        summary = payload["data"]["sumario"]
        metadata = summary["metadatos"]
    except (KeyError, TypeError) as error:
        raise BoeResponseError("BOE response is missing data.sumario metadata.") from error

    raw_date = _required_text(metadata, "fecha_publicacion", "metadatos")
    try:
        publication_date = date.fromisoformat(
            f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
        )
    except ValueError as error:
        raise BoeResponseError(f"Invalid BOE publication date: {raw_date!r}.") from error
    if publication_date != requested_date:
        raise BoeResponseError(
            f"BOE returned {publication_date:%Y%m%d} for requested date "
            f"{requested_date:%Y%m%d}."
        )

    publication = _required_text(metadata, "publicacion", "metadatos")
    records: list[BoeRecord] = []
    for daily_issue in _as_list(summary.get("diario")):
        for section in _as_list(daily_issue.get("seccion")):
            for department in _as_list(section.get("departamento")):
                for heading in _as_list(department.get("epigrafe")):
                    for item in _as_list(heading.get("item")):
                        identifier = _required_text(item, "identificador", "item")
                        title = _required_text(item, "titulo", "item")
                        url_html = item.get("url_html")
                        if not isinstance(url_html, str) or not url_html.startswith(
                            "https://www.boe.es/"
                        ):
                            raise BoeResponseError(
                                f"BOE item {identifier} has no valid official HTML URL."
                            )
                        records.append(
                            BoeRecord(
                                identifier=identifier,
                                control=item.get("control"),
                                title=title,
                                publication_date=publication_date,
                                section_code=section.get("codigo"),
                                section_name=section.get("nombre"),
                                department_code=department.get("codigo"),
                                department_name=department.get("nombre"),
                                heading=heading.get("nombre"),
                                source_url=url_html,
                            )
                        )

    return BoeDailySummary(
        publication_date=publication_date,
        publication=publication,
        records=tuple(records),
    )


class BoeClient:
    """Fetch and parse the official BOE daily-summary endpoint."""

    def __init__(
        self,
        base_url: str = "https://www.boe.es/datosabiertos/api",
        timeout_seconds: float = 15,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero.")
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def get_daily_summary(self, publication_date: date) -> BoeDailySummary:
        url = f"{self.base_url}/boe/sumario/{publication_date:%Y%m%d}"
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "open-data-pipeline/0.1 (public-data portfolio project)",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code == 404:
                raise BoeNotFoundError(
                    f"No BOE daily summary for {publication_date:%Y%m%d}."
                ) from error
            raise BoeUpstreamError(f"BOE API returned HTTP {error.code}.") from error
        except (URLError, TimeoutError, OSError) as error:
            raise BoeUpstreamError("Could not reach BOE API.") from error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise BoeResponseError("BOE response is not valid UTF-8 JSON.") from error
        return parse_daily_summary(payload, publication_date)
