"""Date-alignment tests for jma.parse_forecast (17:00 report structure)."""

import unittest

import jma

OFFICE = jma.Office(code="130000", name="東京都", children=["130010"])


def payload(report, short_temps):
    """Weekly block starts tomorrow (12/13), first-day temps blank."""
    return [
        {
            "publishingOffice": "気象庁",
            "reportDatetime": report,
            "timeSeries": [
                {
                    "timeDefines": ["2026-12-12T17:00:00+09:00", "2026-12-13T00:00:00+09:00"],
                    "areas": [{
                        "area": {"name": "東京地方", "code": "130010"},
                        "weatherCodes": ["211", "212"],
                        "weathers": ["くもり", "くもり　夜遅く　雨"],
                        "winds": ["北東の風", "北の風"],
                        "waves": ["0.5メートル", "1メートル"],
                    }],
                },
                {
                    "timeDefines": [t for t, _ in short_temps],
                    "areas": [{
                        "area": {"name": "東京", "code": "44132"},
                        "temps": [v for _, v in short_temps],
                    }],
                },
            ],
        },
        {
            "publishingOffice": "気象庁",
            "reportDatetime": report,
            "timeSeries": [
                {
                    "timeDefines": [f"2026-12-{d}T00:00:00+09:00" for d in range(13, 20)],
                    "areas": [{
                        "area": {"name": "東京地方", "code": "130010"},
                        "weatherCodes": ["212", "203", "101", "200", "202", "201", "201"],
                        "pops": ["", "90", "20", "40", "60", "30", "30"],
                        "reliabilities": ["", "", "A", "B", "B", "B", "B"],
                    }],
                },
                {
                    "timeDefines": [f"2026-12-{d}T00:00:00+09:00" for d in range(13, 20)],
                    "areas": [{
                        "area": {"name": "東京", "code": "44132"},
                        "tempsMin": ["", "6", "5", "3", "4", "8", "7"],
                        "tempsMax": ["", "8", "10", "11", "10", "15", "13"],
                    }],
                },
            ],
        },
    ]


class EveningReportTest(unittest.TestCase):
    def setUp(self):
        self.fc = jma.parse_forecast(
            payload(
                "2026-12-12T17:00:00+09:00",
                [("2026-12-13T00:00:00+09:00", "7"), ("2026-12-13T09:00:00+09:00", "12")],
            ),
            OFFICE,
            OFFICE.children,
        )

    def test_tomorrow_not_dropped(self):
        days = self.fc.forecast_days
        self.assertEqual(len(days), 6)
        self.assertEqual(days[0].date.day, 13)
        self.assertEqual(days[1].date.day, 14)

    def test_tomorrow_temps_filled_from_short_series(self):
        tomorrow = self.fc.forecast_days[0]
        self.assertEqual((tomorrow.temp_min, tomorrow.temp_max), (7, 12))

    def test_today_temps_not_tomorrows(self):
        self.assertIsNone(self.fc.today_temp_min)
        self.assertIsNone(self.fc.today_temp_max)

    def test_weather_code_is_todays(self):
        self.assertEqual(self.fc.weather_code, "211")


class MorningReportTest(unittest.TestCase):
    def test_today_temps_from_today_entries(self):
        fc = jma.parse_forecast(
            payload(
                "2026-12-12T05:00:00+09:00",
                [("2026-12-12T09:00:00+09:00", "14"), ("2026-12-13T00:00:00+09:00", "7")],
            ),
            OFFICE,
            OFFICE.children,
        )
        self.assertEqual(fc.today_temp_max, 14)
        self.assertIsNone(fc.today_temp_min)
        self.assertEqual(fc.forecast_days[0].temp_min, 7)


if __name__ == "__main__":
    unittest.main()
