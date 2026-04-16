import json
import unittest
from typing import Any

import httpx

from grafanapy import AsyncGrafanaClient, GrafanaClient
from grafanapy.snapshots import SnapshotBuildOptions


def _mock_grafana_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path

    if path == "/api/health":
        return httpx.Response(200, json={"version": "12.0.0", "database": "ok"})

    if path.startswith("/api/dashboards/uid/"):
        uid = path.split("/")[-1]
        return httpx.Response(
            200,
            json={
                "meta": {"type": "db", "slug": uid},
                "dashboard": {
                    "uid": uid,
                    "title": "Example",
                    "templating": {"list": [{"name": "cluster", "current": {"text": "x", "value": "x"}}]},
                    "panels": [
                        {
                            "id": 10,
                            "type": "row",
                            "title": "Row",
                            "panels": [
                                {
                                    "id": 1,
                                    "type": "timeseries",
                                    "targets": [
                                        {
                                            "refId": "A",
                                            "datasource": {"uid": "ds1", "type": "prometheus"},
                                            "expr": "up",
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                },
            },
        )

    if path == "/api/ds/query":
        body = json.loads(request.content.decode("utf-8"))
        assert "intervalMs" in body
        assert "maxDataPoints" in body
        # common DataFrame-like shape (simplified)
        return httpx.Response(
            200,
            json={
                "results": {
                    "A": {
                        "frames": [
                            {
                                "schema": {
                                    "fields": [
                                        {"name": "Time", "type": "time"},
                                        {"name": "Value", "type": "number"},
                                    ]
                                },
                                "data": {
                                    "values": [
                                        [1000, 3000],  # missing 2000
                                        [1, 3],
                                    ]
                                },
                            }
                        ],
                        "meta": {"executedQueryString": body["queries"][0].get("expr")},
                    }
                }
            },
        )

    if path == "/api/snapshots":
        body = json.loads(request.content.decode("utf-8"))
        # ensure we embedded snapshotData on panel
        row = body["dashboard"]["panels"][0]
        panel = row["panels"][0]
        assert "snapshotData" in panel, "snapshotData should be embedded"
        # ensure we aligned to include missing points
        values = panel["snapshotData"]["results"]["A"]["frames"][0]["data"]["values"]
        assert values[0] == [1000, 2000, 3000]
        return httpx.Response(200, json={"key": "k", "deleteKey": "d", "url": "http://g/snapshot/k"})

    return httpx.Response(404, json={"message": f"not found: {path}"})


class TestSnapshotBuilderSync(unittest.TestCase):
    def test_builds_and_creates_snapshot(self) -> None:
        transport = httpx.MockTransport(_mock_grafana_handler)
        httpx_client = httpx.Client(transport=transport, base_url="http://grafana")

        client = GrafanaClient(host="grafana", port=80, token="t", httpx_client=httpx_client)
        ref = client.snapshots.create_ui_like_dashboard_snapshot(
            "uid1",
            options=SnapshotBuildOptions(
                name="snap",
                variables={"cluster": "prod"},
            ),
        )
        self.assertEqual(ref.key, "k")


class TestSnapshotBuilderAsync(unittest.IsolatedAsyncioTestCase):
    async def test_builds_and_creates_snapshot(self) -> None:
        transport = httpx.MockTransport(_mock_grafana_handler)
        httpx_client = httpx.AsyncClient(transport=transport, base_url="http://grafana")

        client = AsyncGrafanaClient(host="grafana", port=80, token="t", httpx_client=httpx_client)
        ref = await client.snapshots.create_ui_like_dashboard_snapshot(
            "uid1",
            options=SnapshotBuildOptions(
                name="snap",
                variables={"cluster": "prod"},
            ),
        )
        self.assertEqual(ref.key, "k")
        await client.close()


if __name__ == "__main__":
    unittest.main()

