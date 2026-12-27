import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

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
    if not isinstance(location, str) or not location.strip():
        return {"success": False, "error": "Please provide a valid city name."}

    location = location.strip()

    if len(location) > 100:
        return {"success": False, "error": "City name is too long."}

    if isinstance(forecast_days, bool) or not isinstance(forecast_days, int):
        return {"success": False, "error": "forecast_days must be an integer."}

    if not 1 <= forecast_days <= 7:
        return {"success": False, "error": "forecast_days must be between 1 and 7."}

    try:
        geo_response = requests.get(
            GEOCODING_URL,
            params={
                "name": location,
                "count": 1,
                "language": "en",
                "format": "json",
            },
            timeout=10,
        )
        geo_response.raise_for_status()
        results = geo_response.json().get("results", [])

        if not results:
            return {
                "success": False,
                "error": f"No matching location found for '{location}'. Please check the city name.",
            }

        place = results[0]

        weather_response = requests.get(
            WEATHER_URL,
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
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
            timeout=10,
        )
        weather_response.raise_for_status()
        weather_data = weather_response.json()

        current = weather_data.get("current")
        if not current:
            return {
                "success": False,
                "error": "Weather data is currently unavailable for this location.",
            }

        daily = weather_data.get("daily", {})
        forecast = []

        for index, date in enumerate(daily.get("time", [])):
            forecast.append({
                "date": date,
                "condition": WEATHER_CODES.get(
                    daily["weather_code"][index], "Unknown"
                ),
                "temperature_max_c": daily["temperature_2m_max"][index],
                "temperature_min_c": daily["temperature_2m_min"][index],
                "precipitation_probability_percent": (
                    daily["precipitation_probability_max"][index]
                ),
            })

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
                "wind_direction_degrees": current.get("wind_direction_10m"),
                "observed_at": current.get("time"),
            },
            "daily_forecast": forecast,
            "data_source": "Open-Meteo",
        }

    except requests.exceptions.Timeout:
        return {"success": False, "error": "Weather service timed out. Please try again."}

    except requests.exceptions.HTTPError:
        return {"success": False, "error": "Weather service returned an HTTP error."}

    except requests.exceptions.RequestException:
        return {"success": False, "error": "Could not connect to the weather service."}

    except (KeyError, IndexError, TypeError, ValueError):
        return {"success": False, "error": "Unexpected weather API response."}
