import logging

import requests


logger = logging.getLogger(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

REQUEST_TIMEOUT = 10

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def get_weather(location: str, forecast_days: int = 1) -> dict:
    """Fetch current weather and daily forecasts for a city."""

    # Validate location.
    if not isinstance(location, str) or not location.strip():
        return {
            "success": False,
            "error": "Please provide a valid city name.",
        }

    location = location.strip()

    if len(location) > 100:
        return {
            "success": False,
            "error": "City name is too long.",
        }

    # Validate forecast duration.
    if isinstance(forecast_days, bool) or not isinstance(forecast_days, int):
        return {
            "success": False,
            "error": "forecast_days must be an integer.",
        }

    if not 1 <= forecast_days <= 7:
        return {
            "success": False,
            "error": "forecast_days must be between 1 and 7.",
        }

    try:
        # Resolve city coordinates.
        geo_response = requests.get(
            GEOCODING_URL,
            params={
                "name": location,
                "count": 1,
                "language": "en",
                "format": "json",
            },
            timeout=REQUEST_TIMEOUT,
        )

        geo_response.raise_for_status()

        geo_data = geo_response.json()

        if not isinstance(geo_data, dict):
            raise ValueError("Invalid geocoding response.")

        results = geo_data.get("results", [])

        if not isinstance(results, list) or not results:
            return {
                "success": False,
                "error": (
                    f"No matching location found for '{location}'. "
                    "Please check the city name."
                ),
            }

        place = results[0]

        if not isinstance(place, dict):
            raise ValueError("Invalid location information.")

        latitude = place["latitude"]
        longitude = place["longitude"]

        # Fetch current weather and forecast.
        weather_response = requests.get(
            WEATHER_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,relative_humidity_2m,"
                    "apparent_temperature,is_day,precipitation,"
                    "rain,showers,weather_code,wind_speed_10m,"
                    "wind_direction_10m"
                ),
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max,sunrise,sunset"
                ),
                "forecast_days": forecast_days,
                "timezone": "auto",
            },
            timeout=REQUEST_TIMEOUT,
        )

        weather_response.raise_for_status()

        weather_data = weather_response.json()

        if not isinstance(weather_data, dict):
            raise ValueError("Invalid weather response.")

        current = weather_data.get("current")

        if not isinstance(current, dict) or not current:
            return {
                "success": False,
                "error": (
                    "Weather data is currently unavailable "
                    "for this location."
                ),
            }

        # Validate daily forecast structure.
        daily = weather_data.get("daily", {})

        if not isinstance(daily, dict):
            raise ValueError("Invalid daily forecast response.")

        dates = daily.get("time", [])
        weather_codes = daily.get("weather_code", [])
        max_temperatures = daily.get("temperature_2m_max", [])
        min_temperatures = daily.get("temperature_2m_min", [])
        precipitation_probabilities = daily.get(
            "precipitation_probability_max", []
        )

        required_arrays = [
            dates,
            weather_codes,
            max_temperatures,
            min_temperatures,
        ]

        if not all(isinstance(values, list) for values in required_arrays):
            raise ValueError("Invalid forecast data arrays.")

        if any(len(values) < len(dates) for values in required_arrays):
            raise ValueError("Incomplete daily forecast data.")

        if not isinstance(precipitation_probabilities, list):
            precipitation_probabilities = []

        # Build forecast entries safely.
        forecast = []

        for index, date in enumerate(dates):
            weather_code = weather_codes[index]

            forecast.append({
                "date": date,
                "condition": WEATHER_CODES.get(
                    weather_code, "Unknown"
                ),
                "temperature_max_c": max_temperatures[index],
                "temperature_min_c": min_temperatures[index],
                "precipitation_probability_percent": (
                    precipitation_probabilities[index]
                    if index < len(precipitation_probabilities)
                    else None
                ),
            })

        logger.info(
            "Weather data retrieved successfully | location=%s",
            location,
        )

        return {
            "success": True,
            "location": {
                "requested_name": location,
                "resolved_name": place.get("name"),
                "admin1": place.get("admin1"),
                "country": place.get("country"),
                "timezone": weather_data.get("timezone"),
            },
            "current_weather": {
                "temperature_c": current.get("temperature_2m"),
                "feels_like_c": current.get("apparent_temperature"),
                "humidity_percent": current.get("relative_humidity_2m"),
                "condition": WEATHER_CODES.get(
                    current.get("weather_code"), "Unknown"
                ),
                "precipitation_mm": current.get("precipitation"),
                "rain_mm": current.get("rain"),
                "showers_mm": current.get("showers"),
                "wind_speed_kmh": current.get("wind_speed_10m"),
                "wind_direction_degrees": current.get(
                    "wind_direction_10m"
                ),
                "observed_at": current.get("time"),
            },
            "daily_forecast": forecast,
            "data_source": "Open-Meteo",
        }

    except requests.exceptions.Timeout:
        logger.warning(
            "Weather service request timed out | location=%s",
            location,
        )

        return {
            "success": False,
            "error": "Weather service timed out. Please try again.",
        }

    except requests.exceptions.HTTPError:
        logger.exception(
            "Weather service returned an HTTP error | location=%s",
            location,
        )

        return {
            "success": False,
            "error": "Weather service returned an HTTP error.",
        }

    except requests.exceptions.RequestException:
        logger.exception(
            "Weather service connection failed | location=%s",
            location,
        )

        return {
            "success": False,
            "error": "Could not connect to the weather service.",
        }

    except (KeyError, IndexError, TypeError, ValueError):
        logger.exception(
            "Unexpected weather API response | location=%s",
            location,
        )

        return {
            "success": False,
            "error": "Unexpected weather API response.",
        }
