from __future__ import annotations

from typing import Any, Optional

import httpx

from grafanapy.errors import raise_for_status
from grafanapy.transport.base import GrafanaAuth, GrafanaServer, RequestOptions, join_url


class SyncHttpxTransport:
    def __init__(
        self,
        *,
        server: GrafanaServer,
        auth: GrafanaAuth = GrafanaAuth(),
        options: RequestOptions = RequestOptions(),
        httpx_client: Optional[httpx.Client] = None,
        **httpx_kwargs: Any,
    ) -> None:
        self.server = server
        self.auth = auth
        self.options = options

        client_auth: Optional[httpx.Auth] = None
        if not auth.token and auth.login and auth.password:
            client_auth = httpx.BasicAuth(auth.login, auth.password)

        self._client = httpx_client or httpx.Client(
            auth=client_auth,
            headers=auth.build_headers(),
            timeout=options.timeout_s,
            **httpx_kwargs,
        )

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        full_url = join_url(self.server.base_url, url)
        headers = kwargs.pop("headers", None)
        if headers is not None:
            kwargs["headers"] = self.options.merged_headers({**self.auth.build_headers(), **dict(headers)})
        else:
            kwargs["headers"] = self.options.merged_headers(self.auth.build_headers())

        resp = self._client.request(method, full_url, timeout=self.options.timeout_s, **kwargs)
        raise_for_status(resp)
        return resp

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> SyncHttpxTransport:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

