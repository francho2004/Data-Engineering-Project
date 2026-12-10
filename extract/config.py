"""Runtime settings, read from environment variables so Docker and local runs behave the same."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_GOODREADS_BASE_URL = "https://mcauleylab.ucsd.edu/public_datasets/gdrive/goodreads"
DEFAULT_WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"
# Wikidata requires a descriptive User-Agent for automated clients.
DEFAULT_USER_AGENT = "DataEngLab-Goodreads-Extractor/1.0 (university coursework; python-requests)"


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    goodreads_base_url: str = DEFAULT_GOODREADS_BASE_URL
    wikidata_endpoint: str = DEFAULT_WIKIDATA_ENDPOINT
    user_agent: str = DEFAULT_USER_AGENT
    request_interval_s: float = 1.0
    http_timeout_s: float = 120.0
    max_retries: int = 5

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def goodreads_dir(self) -> Path:
        return self.raw_dir / "goodreads"

    @property
    def wikidata_dir(self) -> Path:
        return self.raw_dir / "wikidata"

    @property
    def manifest_path(self) -> Path:
        return self.raw_dir / "_manifest.json"

    @classmethod
    def from_env(cls, data_dir: str | None = None) -> "Settings":
        env = os.environ
        return cls(
            data_dir=Path(data_dir or env.get("DATA_DIR", "data")).resolve(),
            goodreads_base_url=env.get("GOODREADS_BASE_URL", DEFAULT_GOODREADS_BASE_URL).rstrip("/"),
            wikidata_endpoint=env.get("WIKIDATA_ENDPOINT", DEFAULT_WIKIDATA_ENDPOINT),
            user_agent=env.get("EXTRACT_USER_AGENT", DEFAULT_USER_AGENT),
            request_interval_s=float(env.get("WIKIDATA_REQUEST_INTERVAL_S", "1.0")),
            http_timeout_s=float(env.get("HTTP_TIMEOUT_S", "120")),
            max_retries=int(env.get("HTTP_MAX_RETRIES", "5")),
        )
