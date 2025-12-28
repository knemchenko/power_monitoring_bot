import unittest
from formatters import (
    get_hour_declension,
    get_minute_declension,
    get_day_declension,
    format_time_difference,
    format_message,
)


class TestFormatters(unittest.TestCase):
    def test_get_hour_declension(self):
        self.assertEqual(get_hour_declension(1), "годину")
        self.assertEqual(get_hour_declension(2), "години")
        self.assertEqual(get_hour_declension(5), "годин")

    def test_get_minute_declension(self):
        self.assertEqual(get_minute_declension(1), "хвилину")
        self.assertEqual(get_minute_declension(2), "хвилини")
        self.assertEqual(get_minute_declension(5), "хвилин")

    def test_get_day_declension(self):
        self.assertEqual(get_day_declension(1), "день")
        self.assertEqual(get_day_declension(2), "дні")
        self.assertEqual(get_day_declension(5), "днів")

    def test_format_time_difference(self):
        self.assertEqual(format_time_difference(1), "1 хвилину")
        self.assertEqual(format_time_difference(61), "1 годину 1 хвилину")
        self.assertEqual(format_time_difference(1501), "1 день 1 годину 1 хвилину")

    def test_format_message(self):
        self.assertEqual(
            format_message(1, 61),
            "🟢 Вуху! Світло з'явилось!\nСвітла не було 1 годину 1 хвилину.",
        )
        self.assertEqual(
            format_message(0, 1),
            "🔴 Сумні новини, світло зникло (((\nСвітло було 1 хвилину.",
        )


if __name__ == "__main__":
    unittest.main()
