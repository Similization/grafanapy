import unittest
from datetime import datetime, timezone

from grafanapy.time import TimeRange, to_epoch_ms


class TestTimeRange(unittest.TestCase):
    def test_to_epoch_ms_datetime(self) -> None:
        dt = datetime(2020, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(to_epoch_ms(dt), 1577836800000)

    def test_to_epoch_ms_seconds_vs_ms(self) -> None:
        self.assertEqual(to_epoch_ms(1_577_836_800), 1577836800000)  # seconds
        self.assertEqual(to_epoch_ms(1_577_836_800_000), 1577836800000)  # ms

    def test_relative_now_expression(self) -> None:
        now = datetime(2020, 1, 1, 0, 0, 10, tzinfo=timezone.utc)
        self.assertEqual(to_epoch_ms("now", now=now), 1577836810000)
        self.assertEqual(to_epoch_ms("now-10s", now=now), 1577836800000)

    def test_time_range_pair(self) -> None:
        now = datetime(2020, 1, 1, 0, 0, 10, tzinfo=timezone.utc)
        tr = TimeRange(from_="now-10s", to="now")
        self.assertEqual(tr.to_epoch_ms(now=now), (1577836800000, 1577836810000))

    def test_invalid_expression_raises(self) -> None:
        now = datetime(2020, 1, 1, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            to_epoch_ms("yesterday", now=now)


if __name__ == "__main__":
    unittest.main()

