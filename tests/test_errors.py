import unittest

import httpx

from grafanapy.errors import (
    AuthenticationError,
    GrafanaHTTPError,
    PermissionDeniedError,
    raise_for_status,
)


class TestErrors(unittest.TestCase):
    def test_401_maps_to_authentication_error(self) -> None:
        req = httpx.Request("GET", "http://grafana/api/health")
        resp = httpx.Response(401, json={"message": "Unauthorized"}, request=req)
        with self.assertRaises(AuthenticationError) as ctx:
            raise_for_status(resp)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_403_maps_to_permission_denied(self) -> None:
        req = httpx.Request("GET", "http://grafana/api/health")
        resp = httpx.Response(403, json={"message": "Forbidden"}, request=req)
        with self.assertRaises(PermissionDeniedError) as ctx:
            raise_for_status(resp)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_other_status_raises_generic_http_error_with_message(self) -> None:
        req = httpx.Request("GET", "http://grafana/api/health")
        resp = httpx.Response(404, json={"message": "Not found"}, request=req)
        with self.assertRaises(GrafanaHTTPError) as ctx:
            raise_for_status(resp)
        self.assertEqual(ctx.exception.status_code, 404)
        self.assertIn("Not found", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

