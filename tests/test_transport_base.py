import unittest

from grafanapy.transport.base import GrafanaAuth, GrafanaServer, RequestOptions, join_url


class TestTransportBase(unittest.TestCase):
    def test_join_url_accepts_full_url(self) -> None:
        self.assertEqual(join_url("http://a", "https://b/x"), "https://b/x")

    def test_join_url_joins_path(self) -> None:
        self.assertEqual(join_url("http://a", "/x"), "http://a/x")
        self.assertEqual(join_url("http://a/", "x"), "http://a/x")

    def test_auth_headers(self) -> None:
        auth = GrafanaAuth(token="t")
        self.assertEqual(auth.build_headers()["Authorization"], "Bearer t")

    def test_server_base_url(self) -> None:
        s = GrafanaServer(host="h", port=123, protocol="https")
        self.assertEqual(s.base_url, "https://h:123")

    def test_request_options_merge_headers(self) -> None:
        opts = RequestOptions(headers={"x": "1"})
        merged = opts.merged_headers({"a": "b"})
        self.assertEqual(merged["a"], "b")
        self.assertEqual(merged["x"], "1")


if __name__ == "__main__":
    unittest.main()

