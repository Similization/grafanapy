from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional


@dataclass(frozen=True)
class GrafanaAuth:
    token: Optional[str] = None
    login: Optional[str] = None
    password: Optional[str] = None

    def build_headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}


@dataclass(frozen=True)
class GrafanaServer:
    host: str = "localhost"
    port: int = 3000
    protocol: str = "http"

    @property
    def base_url(self) -> str:
        return f"{self.protocol}://{self.host}:{self.port}"


@dataclass(frozen=True)
class RequestOptions:
    timeout_s: Optional[float] = 90.0
    headers: Optional[Mapping[str, str]] = None

    def merged_headers(self, base: Mapping[str, str]) -> dict[str, str]:
        merged = dict(base)
        if self.headers:
            merged.update(dict(self.headers))
        return merged


def join_url(base_url: str, path_or_url: str) -> str:
    if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
        return path_or_url
    if not path_or_url.startswith("/"):
        path_or_url = "/" + path_or_url
    return base_url.rstrip("/") + path_or_url


Json = Any

