import unittest

from grafanapy.snapshots.normalizers import normalize_ds_query_response


class TestNormalizer(unittest.TestCase):
    def test_aligns_missing_midpoint(self) -> None:
        payload = {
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
                            "data": {"values": [[1000, 3000], [1, 3]]},
                        }
                    ]
                }
            }
        }
        out = normalize_ds_query_response(payload, full_points=True, fill="null")
        values = out["results"]["A"]["frames"][0]["data"]["values"]
        self.assertEqual(values[0], [1000, 2000, 3000])

    def test_previous_fill(self) -> None:
        payload = {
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
                            "data": {"values": [[1000, 3000], [1, 3]]},
                        }
                    ]
                }
            }
        }
        out = normalize_ds_query_response(payload, full_points=True, fill="previous")
        values = out["results"]["A"]["frames"][0]["data"]["values"]
        self.assertEqual(values[1], [1, 1, 3])

    def test_series_points_shape(self) -> None:
        payload = {
            "results": {
                "A": {
                    "series": [
                        {
                            "name": "x",
                            "points": [
                                [1, 1000],
                                [3, 3000],
                            ],
                        }
                    ]
                }
            }
        }
        out = normalize_ds_query_response(payload, full_points=True, fill="previous")
        points = out["results"]["A"]["series"][0]["points"]
        self.assertEqual(points, [[1, 1000], [1, 2000], [3, 3000]])


if __name__ == "__main__":
    unittest.main()

