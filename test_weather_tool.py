import unittest
from unittest.mock import Mock, patch

import requests

import weather_tool
from weather_tool import get_weather, GEOCODING_URL, WEATHER_URL


class TestWeatherTool(unittest.TestCase):

    def setUp(self):
        with weather_tool._WEATHER_CACHE_LOCK:
            weather_tool._WEATHER_CACHE.clear()

    def create_geocoding_response(self):
        response = Mock()
        response.json.return_value = {
            "results": [{
                "name": "Hyderabad",
                "latitude": 17.385,
                "longitude": 78.4867,
                "country": "India",
                "admin1": "Telangana",
            }]
        }
        response.raise_for_status.return_value = None
        return response

    def create_weather_response(self):
        response = Mock()
        response.json.return_value = {
            "timezone": "Asia/Kolkata",
            "current": {
                "temperature_2m": 25.0,
                "relative_humidity_2m": 60,
                "apparent_temperature": 26.0,
                "weather_code": 0,
                "precipitation": 0.0,
                "rain": 0.0,
                "showers": 0.0,
                "wind_speed_10m": 8.0,
                "wind_direction_10m": 180,
                "time": "2026-12-27T11:00",
            },
            "daily": {
                "time": ["2026-12-27"],
                "weather_code": [0],
                "temperature_2m_max": [30.0],
                "temperature_2m_min": [20.0],
                "precipitation_probability_max": [10],
            },
        }
        response.raise_for_status.return_value = None
        return response

    def test_empty_location(self):
        result = get_weather("")
        self.assertFalse(result["success"])
        self.assertIn("valid city name", result["error"])

    def test_invalid_location_type(self):
        result = get_weather(123)
        self.assertFalse(result["success"])
        self.assertIn("valid city name", result["error"])

    def test_city_name_too_long(self):
        result = get_weather("A" * 101)
        self.assertFalse(result["success"])
        self.assertIn("too long", result["error"])

    def test_invalid_forecast_days(self):
        result = get_weather("Hyderabad", 10)
        self.assertFalse(result["success"])
        self.assertIn("between 1 and 7", result["error"])

    def test_boolean_forecast_days(self):
        result = get_weather("Hyderabad", True)
        self.assertFalse(result["success"])
        self.assertIn("integer", result["error"])

    @patch("weather_tool.requests.get")
    def test_city_not_found(self, mock_get):
        response = Mock()
        response.json.return_value = {"results": []}
        response.raise_for_status.return_value = None
        mock_get.return_value = response

        result = get_weather("XYZABC")

        self.assertFalse(result["success"])
        self.assertIn("No matching location", result["error"])
        mock_get.assert_called_once()

    @patch("weather_tool.requests.get")
    def test_successful_weather_response(self, mock_get):
        mock_get.side_effect = [
            self.create_geocoding_response(),
            self.create_weather_response(),
        ]

        result = get_weather("Hyderabad")

        self.assertTrue(result["success"])
        self.assertEqual(
            result["location"]["resolved_name"], "Hyderabad"
        )
        self.assertEqual(
            result["current_weather"]["temperature_c"], 25.0
        )
        self.assertEqual(
            result["current_weather"]["condition"], "Clear sky"
        )
        self.assertEqual(len(result["daily_forecast"]), 1)
        self.assertEqual(result["data_source"], "Open-Meteo")
        self.assertEqual(mock_get.call_count, 2)
        self.assertEqual(
            mock_get.call_args_list[0].args[0], GEOCODING_URL
        )
        self.assertEqual(
            mock_get.call_args_list[1].args[0], WEATHER_URL
        )

    @patch("weather_tool.requests.get")
    def test_api_timeout(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout
        result = get_weather("Hyderabad")
        self.assertFalse(result["success"])
        self.assertIn("timed out", result["error"])

    @patch("weather_tool.requests.get")
    def test_api_connection_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError
        result = get_weather("Hyderabad")
        self.assertFalse(result["success"])
        self.assertIn("Could not connect", result["error"])

    @patch("weather_tool.requests.get")
    def test_geocoding_http_error(self, mock_get):
        response = self.create_geocoding_response()
        response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError
        )
        mock_get.return_value = response

        result = get_weather("Hyderabad")

        self.assertFalse(result["success"])
        self.assertIn("HTTP error", result["error"])

    @patch("weather_tool.requests.get")
    def test_weather_http_error(self, mock_get):
        geocoding_response = self.create_geocoding_response()
        weather_response = self.create_weather_response()
        weather_response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError
        )
        mock_get.side_effect = [
            geocoding_response,
            weather_response,
        ]

        result = get_weather("Hyderabad")

        self.assertFalse(result["success"])
        self.assertIn("HTTP error", result["error"])

    @patch("weather_tool.requests.get")
    def test_malformed_geocoding_response(self, mock_get):
        response = Mock()
        response.json.return_value = []
        response.raise_for_status.return_value = None
        mock_get.return_value = response

        result = get_weather("Hyderabad")

        self.assertFalse(result["success"])
        self.assertIn("Unexpected", result["error"])

    @patch("weather_tool.requests.get")
    def test_missing_current_weather(self, mock_get):
        geocoding_response = self.create_geocoding_response()
        weather_response = Mock()
        weather_response.json.return_value = {"current": None}
        weather_response.raise_for_status.return_value = None
        mock_get.side_effect = [
            geocoding_response,
            weather_response,
        ]

        result = get_weather("Hyderabad")

        self.assertFalse(result["success"])
        self.assertIn("unavailable", result["error"])

    @patch("weather_tool.requests.get")
    def test_incomplete_daily_forecast(self, mock_get):
        geocoding_response = self.create_geocoding_response()
        weather_response = self.create_weather_response()
        weather_response.json.return_value["daily"] = {
            "time": ["2026-12-27", "2026-12-28"],
            "weather_code": [0],
            "temperature_2m_max": [30.0, 31.0],
            "temperature_2m_min": [20.0, 21.0],
            "precipitation_probability_max": [10, 20],
        }
        mock_get.side_effect = [
            geocoding_response,
            weather_response,
        ]

        result = get_weather("Hyderabad", 2)

        self.assertFalse(result["success"])
        self.assertIn("Unexpected", result["error"])

    @patch("weather_tool.requests.get")
    def test_repeated_request_uses_cache(self, mock_get):
        mock_get.side_effect = [
            self.create_geocoding_response(),
            self.create_weather_response(),
        ]

        first = get_weather("Hyderabad")
        second = get_weather("Hyderabad")

        self.assertTrue(first["success"])
        self.assertTrue(second["success"])
        self.assertEqual(first, second)
        self.assertEqual(mock_get.call_count, 2)

    @patch("weather_tool.requests.get")
    def test_different_forecast_days_use_separate_cache_entries(
        self, mock_get
    ):
        first_weather = self.create_weather_response()
        second_weather = self.create_weather_response()
        second_weather.json.return_value["daily"] = {
            "time": ["2026-12-27", "2026-12-28"],
            "weather_code": [0, 1],
            "temperature_2m_max": [30.0, 31.0],
            "temperature_2m_min": [20.0, 21.0],
            "precipitation_probability_max": [10, 20],
        }

        mock_get.side_effect = [
            self.create_geocoding_response(),
            first_weather,
            self.create_geocoding_response(),
            second_weather,
        ]

        first = get_weather("Hyderabad", 1)
        second = get_weather("Hyderabad", 2)

        self.assertTrue(first["success"])
        self.assertTrue(second["success"])
        self.assertEqual(mock_get.call_count, 4)

    @patch("weather_tool.requests.get")
    def test_weather_rate_limit(self, mock_get):
        geocoding_response = self.create_geocoding_response()
        weather_response = self.create_weather_response()

        rate_limit_error = requests.exceptions.HTTPError(
            "429 Too Many Requests"
        )
        rate_limit_error.response = Mock()
        rate_limit_error.response.status_code = 429
        weather_response.raise_for_status.side_effect = rate_limit_error

        mock_get.side_effect = [
            geocoding_response,
            weather_response,
        ]

        result = get_weather("Hyderabad")

        self.assertFalse(result["success"])
        self.assertIn("rate-limited", result["error"])
        self.assertEqual(mock_get.call_count, 2)


    @patch("weather_tool.requests.get")
    def test_stale_cache_is_used_when_weather_api_is_rate_limited(
        self, mock_get
    ):
        rate_limit_error = requests.exceptions.HTTPError(
            "429 Too Many Requests"
        )
        rate_limit_error.response = Mock()
        rate_limit_error.response.status_code = 429

        rate_limited_weather = self.create_weather_response()
        rate_limited_weather.raise_for_status.side_effect = rate_limit_error

        mock_get.side_effect = [
            self.create_geocoding_response(),
            self.create_weather_response(),
            self.create_geocoding_response(),
            rate_limited_weather,
        ]

        with patch("weather_tool.time.monotonic") as mock_clock:
            mock_clock.return_value = 0
            first = get_weather("Hyderabad")

            mock_clock.return_value = 3601
            second = get_weather("Hyderabad")

        self.assertTrue(first["success"])
        self.assertTrue(second["success"])
        self.assertEqual(second["cache_status"], "stale")
        self.assertIn("cache_warning", second)
        self.assertEqual(mock_get.call_count, 4)

if __name__ == "__main__":
    unittest.main()
