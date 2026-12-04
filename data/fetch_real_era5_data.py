#!/usr/bin/env python3
"""
Fetch Real Historical Weather Data (1995-2025) from Open-Meteo ERA5 Reanalysis Archive
for 4 Gujarat Districts (Rajkot, Porbandar, Junagadh, Ahmedabad).

Outputs: data/historical_climate_data.csv
"""

import csv
import json
import os
import urllib.request

DISTRICTS = {
    "Rajkot": (22.3039, 70.8022),
    "Porbandar": (21.6417, 69.6293),
    "Junagadh": (21.5222, 70.4579),
    "Ahmedabad": (23.0225, 72.5714),
}

START_YEAR = 1995
END_YEAR = 2025


def fetch_district_daily(lat: float, lon: float) -> dict:
    url = (
        f"https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={lat}&longitude={lon}"
        f"&start_date={START_YEAR}-01-01&end_date={END_YEAR}-12-31"
        f"&daily=temperature_2m_max,precipitation_sum"
        f"&timezone=Asia%2FKolkata"
    )
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))["daily"]


def compute_annual_metrics(district: str, daily: dict) -> list[dict]:
    by_year = {yr: {"sowing_rain": [], "summer_temps": []} for yr in range(START_YEAR, END_YEAR + 1)}

    for dt_str, tmax, rain in zip(
        daily["time"], daily["temperature_2m_max"], daily["precipitation_sum"]
    ):
        yr = int(dt_str[:4])
        month = int(dt_str[5:7])
        if yr not in by_year:
            continue
        if month in (6, 7) and rain is not None:
            by_year[yr]["sowing_rain"].append(float(rain))
        if month in (3, 4, 5, 6) and tmax is not None:
            by_year[yr]["summer_temps"].append(float(tmax))

    rows = []
    for yr in range(START_YEAR, END_YEAR + 1):
        rains = by_year[yr]["sowing_rain"]
        temps = by_year[yr]["summer_temps"]
        total_rain = round(sum(rains), 1)
        max_temp = round(max(temps), 1) if temps else 0.0

        # Longest consecutive dry spell (< 2.5 mm/day) during June-July sowing window
        max_dry = cur_dry = 0
        for r in rains:
            if r < 2.5:
                cur_dry += 1
                max_dry = max(max_dry, cur_dry)
            else:
                cur_dry = 0

        # Indicative modeled crop stress proxy (0-80%) based on sowing rain deficit
        yield_loss_proxy = round(max(0.0, min(80.0, (250.0 - total_rain) / 250.0 * 65.0)), 1)

        rows.append({
            "year": yr,
            "district": district,
            "monsoon_sowing_rainfall_mm": total_rain,
            "consecutive_dry_days": max_dry,
            "max_summer_temp_c": max_temp,
            "historical_yield_loss_pct": yield_loss_proxy,
        })
    return rows


def main():
    all_rows = []
    for district, (lat, lon) in DISTRICTS.items():
        print(f"Fetching real ERA5 data for {district} ({lat}, {lon})...")
        daily = fetch_district_daily(lat, lon)
        all_rows.extend(compute_annual_metrics(district, daily))

    # Sort by year, then district (matching original CSV layout)
    district_order = list(DISTRICTS.keys())
    all_rows.sort(key=lambda r: (r["year"], district_order.index(r["district"])))

    out_path = os.path.join(os.path.dirname(__file__), "historical_climate_data.csv")
    fieldnames = [
        "year",
        "district",
        "monsoon_sowing_rainfall_mm",
        "consecutive_dry_days",
        "max_summer_temp_c",
        "historical_yield_loss_pct",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Saved {len(all_rows)} real ERA5 annual records to {out_path}")


if __name__ == "__main__":
    main()
