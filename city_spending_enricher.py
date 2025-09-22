import csv
import json
import requests
import sys
from pathlib import Path
from urls import URLS
TIMEOUT = 10  
INFILE  = Path("expenses.csv")
OUTFILE = Path("enriched_expenses.json");

def getResponse(url, params):
        r = requests.get(url, params=params, timeout=TIMEOUT)
        r.raise_for_status() 
        return r                   

def geocode(city, country):
    params = {"name": city, "country": country, "count": 1}
    print("Using geocode URL:", URLS.get("GEOCODE"))

    r = getResponse(URLS["GEOCODE"],params)
   
    results = r.json().get("results")
    print( r.json().get("results"))
    if not results:
        raise ValueError(f"No geocode result for {city},{country}")
    return results[0]["latitude"], results[0]["longitude"]

def weather(lat, lon):
    params = {"latitude": lat, "longitude": lon, "current_weather": True}
    r = getResponse(URLS["WEATHER"],params)
 
    cw = r.json()["current_weather"]
    return cw["temperature"], cw["windspeed"], cw["time"]

def fx_to_usd(local_currency, amount):
    params = {"from": local_currency, "to": "USD", "amount": amount,"access_key":"c465fa6a31edc75351e938c282c249bd"}
    r = getResponse(URLS["FX"],params)
    data = r.json()
    return data["info"]["quote"], data["result"]

def enrich_row(row):
    city         = row["city"]
    country_code = row["country_code"]
    currency     = row["local_currency"]
    amount_local = float(row["amount"])

    lat, lon = geocode(city, country_code)
    temp, wind, weather_time = weather(lat, lon)
    fx_rate, amount_usd = fx_to_usd(currency, amount_local)

    return {
        "city": city,
        "country_code": country_code,
        "local_currency": currency,
        "amount_local": amount_local,
        "fx_rate_to_usd": fx_rate,
        "amount_usd": amount_usd,
        "latitude": lat,
        "longitude": lon,
        "temperature_C": temp,
        "windspeed_mps": wind,
        "weather_time": weather_time,
    }

def main():
    if not INFILE.exists():
        sys.exit(f"Input file {INFILE} not found.")
    enriched = []
    with open(INFILE, newline='', encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                enriched.append(enrich_row(row))
                print(f"✓ {row['city']} enriched")
            except Exception as e:
                print(f"⚠️  Skipped {row['city']}: {e}")

    with open(OUTFILE, "w", encoding="utf-8") as out:
        json.dump(enriched, out, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(enriched)} records → {OUTFILE}")

if __name__ == "__main__":
    main()
