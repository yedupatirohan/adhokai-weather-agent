
import unittest
from unittest.mock import Mock, patch

import requests

from weather_tool import get_weather, GEOCODING_URL, WEATHER_URL


class TestWeatherTool(unittest.TestCase):

    def test_empty_location(self):
        result = get_weather("")
        self.assertFalse(result["success"])
        self.assertIn("valid city name", result["error"])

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
        geocoding_response = Mock()
        geocoding_response.json.return_value = {
            "results": [{
                "name": "Hyderabad",
                "latitude": 17.385,
                "longitude": 78.4867,
                "country": "India",
                "admin1": "Telangana",
            }]
        }
        geocoding_response.raise_for_status.return_value = None

        weather_response = Mock()
        weather_response.json.return_value = {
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
        weather_response.raise_for_status.return_value = None

        mock_get.side_effect = [
            geocoding_response,
            weather_response,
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


if __name__ == "__main__":
    unittest.main()
