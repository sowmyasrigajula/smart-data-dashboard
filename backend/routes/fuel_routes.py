import requests
from flask import Blueprint, jsonify, request, g
from jwt_utils import jwt_required

fuel_bp = Blueprint("fuel", __name__, url_prefix="/api")

# Indian cities with their petrolprice.com slugs
CITIES = {
    "Mumbai":"mumbai","Delhi":"delhi","Bangalore":"bangalore","Chennai":"chennai",
    "Hyderabad":"hyderabad","Kolkata":"kolkata","Pune":"pune","Ahmedabad":"ahmedabad",
    "Jaipur":"jaipur","Lucknow":"lucknow","Surat":"surat","Kochi":"kochi",
    "Chandigarh":"chandigarh","Bhopal":"bhopal","Patna":"patna","Nagpur":"nagpur",
}

def _scrape_fuel(city_slug):
    import re
    try:
        url = f"https://www.petrolprice.com/{city_slug}-petrol-price/"
        r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        if not r.ok:
            return None
        text = r.text
        # Find petrol price
        petrol = re.search(r'Petrol[^<]*?(\d+\.\d+)\s*/\s*[Ll]itre', text)
        diesel = re.search(r'Diesel[^<]*?(\d+\.\d+)\s*/\s*[Ll]itre', text)
        # fallback pattern
        if not petrol:
            petrol = re.search(r'"petrol[_\-]?price"[^>]*>.*?(\d{2,3}\.\d{1,2})', text, re.DOTALL)
        prices = re.findall(r'(\d{2,3}\.\d{2})', text[:3000])
        return {"petrol": petrol.group(1) if petrol else None,
                "diesel": diesel.group(1) if diesel else None,
                "raw_prices": prices[:10]}
    except Exception as e:
        print(f"[fuel] {city_slug}: {e}")
        return None

# Static fallback rates (updated March 2026 approximate)
STATIC_RATES = {
    "Mumbai":    {"petrol":103.44,"diesel":89.97,"cng":66.0},
    "Delhi":     {"petrol":94.72, "diesel":87.62,"cng":74.09},
    "Bangalore": {"petrol":102.86,"diesel":88.94,"cng":None},
    "Chennai":   {"petrol":100.75,"diesel":92.34,"cng":None},
    "Hyderabad": {"petrol":107.41,"diesel":95.65,"cng":None},
    "Kolkata":   {"petrol":103.94,"diesel":90.76,"cng":None},
    "Pune":      {"petrol":104.95,"diesel":91.33,"cng":None},
    "Ahmedabad": {"petrol":96.63, "diesel":89.87,"cng":88.0},
    "Jaipur":    {"petrol":104.88,"diesel":90.36,"cng":None},
    "Lucknow":   {"petrol":94.65, "diesel":87.76,"cng":None},
    "Surat":     {"petrol":96.63, "diesel":89.87,"cng":None},
    "Kochi":     {"petrol":107.63,"diesel":96.43,"cng":None},
    "Chandigarh":{"petrol":94.24, "diesel":82.40,"cng":None},
    "Bhopal":    {"petrol":108.65,"diesel":93.90,"cng":None},
    "Patna":     {"petrol":107.24,"diesel":94.04,"cng":None},
    "Nagpur":    {"petrol":104.73,"diesel":91.10,"cng":None},
}

@fuel_bp.get("/fuel")
@jwt_required
def get_fuel():
    city = request.args.get("city","Mumbai")
    if city not in STATIC_RATES:
        city = "Mumbai"
    rates = STATIC_RATES[city]
    all_cities = [{"city":c,"petrol":v["petrol"],"diesel":v["diesel"],"cng":v.get("cng")}
                  for c,v in STATIC_RATES.items()]
    return jsonify({
        "city": city,
        "petrol": rates["petrol"],
        "diesel": rates["diesel"],
        "cng": rates.get("cng"),
        "unit": "per litre (INR)",
        "all_cities": all_cities,
    })