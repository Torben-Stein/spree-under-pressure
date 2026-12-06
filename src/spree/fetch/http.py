"""Polite, cached downloads with a manifest of URL, time and checksum."""

import datetime as dt
import hashlib
import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx

log = logging.getLogger(__name__)


@dataclass
class Fetcher:
    """Download to ``raw``; keep the last good copy when a source is down."""

    raw: Path
    refresh: bool = False
    delay: float = 1.5
    client: httpx.Client = field(
        default_factory=lambda: httpx.Client(
            timeout=180, follow_redirects=True, headers={"User-Agent": "river-data-client/1.0"}
        )
    )

    def __post_init__(self) -> None:
        self.raw.mkdir(parents=True, exist_ok=True)
        self._manifest = self.raw / "manifest.json"
        self.manifest: dict = (
            json.loads(self._manifest.read_text()) if self._manifest.exists() else {}
        )
        self.stale: list[str] = []

    def get(self, name: str, url: str, *, post: bool = False) -> bytes:
        """Return the body for ``url``, from cache unless refreshing."""
        path = self.raw / name
        if path.exists() and not self.refresh:
            return path.read_bytes()
        try:
            body = self._download(url, post)
        except httpx.HTTPError as e:
            if path.exists():
                log.warning("%s unavailable (%s); keeping last good copy", name, e)
                self.stale.append(name)
                return path.read_bytes()
            raise
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        self.manifest[name] = {
            "url": url,
            "fetched_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "sha256": hashlib.sha256(body).hexdigest(),
            "bytes": len(body),
        }
        self._manifest.write_text(json.dumps(self.manifest, indent=1, sort_keys=True))
        return body

    def _download(self, url: str, post: bool) -> bytes:
        for attempt in range(3):
            try:
                r = self.client.post(url) if post else self.client.get(url)
                r.raise_for_status()
                if not r.content:
                    raise httpx.RequestError("empty response")
                time.sleep(self.delay)
                return r.content
            except httpx.HTTPError:
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
        raise AssertionError("unreachable")
