from __future__ import annotations

from typing import Any, Optional

import httpx

from grafanapy.errors import raise_for_status
from grafanapy.transport.base import GrafanaAuth, GrafanaServer, RequestOptions, join_url


class AsyncHttpxTransport:
    def __init__(
        self,
        *,
        server: GrafanaServer,
        auth: GrafanaAuth = GrafanaAuth(),
        options: RequestOptions = RequestOptions(),
        httpx_client: Optional[httpx.AsyncClient] = None,
        **httpx_kwargs: Any,
    ) -> None:
        self.server = server
        self.auth = auth
        self.options = options

        client_auth: Optional[httpx.Auth] = None
        if not auth.token and auth.login and auth.password:
            client_auth = httpx.BasicAuth(auth.login, auth.password)

        self._client = httpx_client or httpx.AsyncClient(
            auth=client_auth,
            headers=auth.build_headers(),
            timeout=options.timeout_s,
            **httpx_kwargs,
        )

    async def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        full_url = join_url(self.server.base_url, url)
        headers = kwargs.pop("headers", None)
        if headers is not None:
            kwargs["headers"] = self.options.merged_headers({**self.auth.build_headers(), **dict(headers)})
        else:
            kwargs["headers"] = self.options.merged_headers(self.auth.build_headers())

        resp = await self._client.request(method, full_url, timeout=self.options.timeout_s, **kwargs)
        raise_for_status(resp)
        return resp

    async def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("POST", url, **kwargs)

    async def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return await self.request("DELETE", url, **kwargs)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncHttpxTransport:
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.aclose()

