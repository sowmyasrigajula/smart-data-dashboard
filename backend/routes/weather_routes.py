import requests
from flask import Blueprint, jsonify, request
from jwt_utils import jwt_required

weather_bp = Blueprint("weather", __name__, url_prefix="/api")

WMO_CODES = {
    0:"Clear Sky",1:"Mainly Clear",2:"Partly Cloudy",3:"Overcast",
    45:"Foggy",48:"Icy Fog",51:"Light Drizzle",53:"Drizzle",55:"Heavy Drizzle",
    61:"Light Rain",63:"Rain",65:"Heavy Rain",71:"Light Snow",73:"Snow",75:"Heavy Snow",
    80:"Rain Showers",81:"Heavy Showers",82:"Violent Showers",
    95:"Thunderstorm",96:"Thunderstorm+Hail",99:"Thunderstorm+Heavy Hail"
}
WMO_ICON = {
    0:"☀️",1:"🌤️",2:"⛅",3:"☁️",45:"🌫️",48:"🌫️",
    51:"🌦️",53:"🌦️",55:"🌧️",61:"🌧️",63:"🌧️",65:"🌧️",
    71:"🌨️",73:"❄️",75:"❄️",80:"🌦️",81:"🌧️",82:"⛈️",
    95:"⛈️",96:"⛈️",99:"⛈️"
}

def geocode(city):
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": city, "format": "json", "limit": 1},
            headers={"User-Agent": "SmartDataDashboard/1.0"},
            timeout=8
        )
        if r.ok and r.json():
            d = r.json()[0]
            return float(d["lat"]), float(d["lon"]), d.get("display_name","").split(",")[0]
    except Exception as e:
        print(f"[weather] geocode error: {e}")
    return None

def get_weather_data(lat, lon):
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat, "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m,wind_direction_10m,uv_index,surface_pressure",
                "hourly": "temperature_2m,precipitation_probability,weather_code",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,sunrise,sunset,uv_index_max,wind_speed_10m_max",
                "timezone": "auto",
                "forecast_days": 7
            },
            timeout=10
        )
        return r.json() if r.ok else None
    except Exception as e:
        print(f"[weather] forecast error: {e}")
        return None

@weather_bp.get("/weather")
@jwt_required
def get_weather():
    city = request.args.get("city", "Hyderabad")
    geo = geocode(city)
    if not geo:
        return jsonify({"message": f"City not found: {city}"}), 404
    lat, lon, name = geo
    data = get_weather_data(lat, lon)
    if not data:
        return jsonify({"message": "Weather service unavailable"}), 502

    cur = data.get("current", {})
    code = cur.get("weather_code", 0)
    daily = data.get("daily", {})
    hourly = data.get("hourly", {})

    # Next 24 hours (hourly)
    hourly_out = []
    times = hourly.get("time", [])[:24]
    temps = hourly.get("temperature_2m", [])[:24]
    prec  = hourly.get("precipitation_probability", [])[:24]
    hcodes= hourly.get("weather_code", [])[:24]
    for i, t in enumerate(times):
        hourly_out.append({
            "time": t[11:16],
            "temp": temps[i] if i < len(temps) else None,
            "precip_prob": prec[i] if i < len(prec) else 0,
            "icon": WMO_ICON.get(hcodes[i] if i < len(hcodes) else 0, "🌡️")
        })

    # 7-day forecast
    forecast = []
    days = daily.get("time", [])
    for i, d in enumerate(days):
        fc = daily.get("weather_code", [])
        forecast.append({
            "date": d,
            "max": daily.get("temperature_2m_max", [None]*7)[i],
            "min": daily.get("temperature_2m_min", [None]*7)[i],
            "precip": daily.get("precipitation_sum", [0]*7)[i],
            "sunrise": daily.get("sunrise", [""])[i][11:16] if i < len(daily.get("sunrise",[])) else "",
            "sunset":  daily.get("sunset",  [""])[i][11:16] if i < len(daily.get("sunset", [])) else "",
            "uv_max":  daily.get("uv_index_max", [0]*7)[i],
            "wind_max":daily.get("wind_speed_10m_max", [0]*7)[i],
            "code": fc[i] if i < len(fc) else 0,
            "icon": WMO_ICON.get(fc[i] if i < len(fc) else 0, "🌡️"),
            "desc": WMO_CODES.get(fc[i] if i < len(fc) else 0, "Unknown")
        })

    return jsonify({
        "city": name, "lat": lat, "lon": lon,
        "timezone": data.get("timezone",""),
        "current": {
            "temp": cur.get("temperature_2m"),
            "feels_like": cur.get("apparent_temperature"),
            "humidity": cur.get("relative_humidity_2m"),
            "wind_speed": cur.get("wind_speed_10m"),
            "wind_dir": cur.get("wind_direction_10m"),
            "pressure": cur.get("surface_pressure"),
            "uv_index": cur.get("uv_index"),
            "precipitation": cur.get("precipitation"),
            "code": code,
            "icon": WMO_ICON.get(code, "🌡️"),
            "description": WMO_CODES.get(code, "Unknown")
        },
        "hourly": hourly_out,
        "forecast": forecast
    })