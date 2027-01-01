import copy
import logging
import threading
import time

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


def _fetch_weather_uncached(location: str, forecast_days: int = 1) -> dict:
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

    except requests.exceptions.HTTPError as exc:
        status_code = (
            exc.response.status_code
            if exc.response is not None
            else None
        )

        if status_code == 429:
            logger.warning(
                "Weather API 429 | location=%s | response=%s | retry_after=%s | remaining=%s",
                location,
                str(exc.response.text)[:1000] if exc.response is not None else "No response body",
                exc.response.headers.get("Retry-After") if exc.response is not None else None,
                exc.response.headers.get("X-RateLimit-Remaining") if exc.response is not None else None,
            )
            return {
                "success": False,
                "error": (
                    "Weather service is temporarily rate-limited. "
                    "Please try again in a few minutes."
                ),
            }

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


# Weather cache: one hour fresh, up to 24 hours as fallback.
WEATHER_CACHE_TTL = 3600
WEATHER_CACHE_MAX_AGE = 86400
_WEATHER_CACHE = {}
_WEATHER_CACHE_LOCK = threading.Lock()


def get_weather(location: str, forecast_days: int = 1) -> dict:
    """Return fresh cached weather or fall back to recent data on API failure."""

    cacheable = (
        isinstance(location, str)
        and isinstance(forecast_days, int)
        and not isinstance(forecast_days, bool)
        and 1 <= forecast_days <= 7
        and bool(location.strip())
    )

    if not cacheable:
        return _fetch_weather_uncached(location, forecast_days)

    cache_key = (location.strip().casefold(), forecast_days)
    now = time.monotonic()

    with _WEATHER_CACHE_LOCK:
        cached = _WEATHER_CACHE.get(cache_key)

        if cached:
            age = now - cached[0]

            if age < WEATHER_CACHE_TTL:
                logger.info("Weather cache hit | location=%s", location)
                return copy.deepcopy(cached[1])

    result = _fetch_weather_uncached(location, forecast_days)

    if result.get("success"):
        with _WEATHER_CACHE_LOCK:
            _WEATHER_CACHE[cache_key] = (time.monotonic(), copy.deepcopy(result))

    elif cached:
        age = time.monotonic() - cached[0]
        is_invalid_location = "No matching location found" in result.get("error", "")

        if age < WEATHER_CACHE_MAX_AGE and not is_invalid_location:
            logger.warning(
                "Using stale weather cache | location=%s | age_minutes=%.1f",
                location,
                age / 60,
            )

            fallback = copy.deepcopy(cached[1])
            fallback["cache_status"] = "stale"
            fallback["cache_age_minutes"] = round(age / 60, 1)
            fallback["cache_warning"] = (
                "Showing previously retrieved weather because the weather "
                "service is temporarily unavailable. This information may "
                "be outdated."
            )
            return fallback

    with _WEATHER_CACHE_LOCK:
        now = time.monotonic()

        expired_keys = [
            key for key, value in _WEATHER_CACHE.items()
            if now - value[0] >= WEATHER_CACHE_MAX_AGE
        ]

        for key in expired_keys:
            _WEATHER_CACHE.pop(key, None)

        while len(_WEATHER_CACHE) > 256:
            oldest_key = min(
                _WEATHER_CACHE,
                key=lambda key: _WEATHER_CACHE[key][0],
            )
            _WEATHER_CACHE.pop(oldest_key, None)

    return result
