# -*- coding: utf-8 -*-
"""
=============================================================================
  Algerian Airline Revenue Data Warehouse -- Realistic Data Generator
=============================================================================
  Based on real data:
    • 39 Algerian airports (IATA codes)
    • 3 Algerian airlines: Air Algérie (AH), Tassili Airlines (SF),
      Antinea Airlines (OH)
    • Real aircraft types in the Air Algérie / Tassili fleet
    • Realistic seasonal patterns, load factors, fares by cabin/route
    • Generates 5 years of data (2019-2023)

  Usage:
    python genratscript.py                   # default: ~2 years, standard size
    python genratscript.py --rows 500000     # larger dataset
    python genratscript.py --start 2019 --end 2024
    python genratscript.py --help
=============================================================================
"""

import argparse
import math
import random
import sys
import time
from datetime import date, datetime, timedelta
from typing import List, Tuple

import psycopg2
from psycopg2 import extras

# ─────────────────────────────────────────────────────────────────────────────
# DATABASE CONFIG  (matches api/config.py)
# ─────────────────────────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "database": "airline_revenue",
    "user":     "postgres",
    "password": "adel",
    "port":     "5432",
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)


# ─────────────────────────────────────────────────────────────────────────────
# REAL ALGERIA AIRPORTS
# ─────────────────────────────────────────────────────────────────────────────
ALGERIA_AIRPORTS = [
    # (IATA, Full Name,                              City)
    ("ALG", "Houari Boumediene Airport",             "Algiers"),
    ("ORN", "Es Senia Airport",                      "Oran"),
    ("CZL", "Mohamed Boudiaf International Airport", "Constantine"),
    ("AAE", "Rabah Bitat Airport",                   "Annaba"),
    ("GHA", "Noumerat Moufdi Zakaria Airport",       "Ghardaia"),
    ("HME", "Oued Irara Airport",                    "Hassi Messaoud"),
    ("BJA", "Soummam Airport",                       "Bejaia"),
    ("QSF", "Ain Arnat Airport",                     "Setif"),
    ("TLM", "Zenata Messali El Hadj Airport",        "Tlemcen"),
    ("OGX", "Ain el Beida Airport",                  "Ouargla"),
    ("GJL", "Ferhat Abbas Airport",                  "Jijel"),
    ("TID", "Bou Chekif Airport",                    "Tiaret"),
    ("BSK", "Biskra Airport",                        "Biskra"),
    ("TMR", "Aguenar Hadj Bey Akhamok Airport",      "Tamanrasset"),
    ("INZ", "In Salah Airport",                      "In Salah"),
    ("AZR", "Touat Cheikh Sidi Mohamed Airport",     "Adrar"),
    ("TIN", "Tindouf Airport",                       "Tindouf"),
    ("ELG", "El Golea Airport",                      "El Golea"),
    ("GHA", "Noumerat Airport",                      "Ghardaia"),
    ("LOO", "Laghouat Airport",                      "Laghouat"),
    ("CBH", "Boudghene Ben Ali Lotfi Airport",       "Bechar"),
    ("TEE", "Cheikh Larbi Tebessi Airport",          "Tebessa"),
    ("BLJ", "Batna Airport",                         "Batna"),
    ("DJG", "Inedbirene Airport",                    "Djanet"),
    ("VVZ", "Takhamalt Airport",                     "Illizi"),
    ("IAM", "Zarzaitine In Amenas Airport",          "In Amenas"),
    ("HRM", "Hassi R Mel Airport",                   "Hassi R'Mel"),
    ("ELU", "Guemar Airport",                        "Guemar"),
    ("TGR", "Sidi Madhi Airport",                    "Touggourt"),
    ("MUW", "Ghriss Airport",                        "Mascara"),
    ("EBH", "El Bayadh Airport",                     "El Bayadh"),
    ("MZW", "Mecheria Airport",                      "Mecheria"),
    ("BUJ", "Bou Saada Airport",                     "Bou Saada"),
    ("CFK", "Ech Cheliff Airport",                   "Chlef"),
    ("QLD", "Blida Airport",                         "Blida"),
    ("TAF", "Tafaraoui Airport",                     "Oran"),
    ("TMX", "Timimoun Airport",                      "Timimoun"),
    ("QDJ", "Tsletsi Airport",                       "Djelfa"),
    ("BMW", "Bordj Badji Mokhtar Airport",           "Bordj Badji Mokhtar"),
    ("BFW", "Sidi Bel Abbes Airport",                "Sidi Bel Abbes"),
]

# Major international destinations served from ALG/ORN/CZL
INTERNATIONAL_AIRPORTS = [
    ("CDG", "Charles de Gaulle Airport",    "Paris"),
    ("ORY", "Orly Airport",                 "Paris"),
    ("LYN", "Lyon-Saint-Exupery Airport",   "Lyon"),
    ("MRS", "Marseille Provence Airport",   "Marseille"),
    ("NCE", "Nice Cote d Azur Airport",     "Nice"),
    ("TLS", "Toulouse-Blagnac Airport",     "Toulouse"),
    ("FCO", "Leonardo da Vinci Airport",    "Rome"),
    ("MAD", "Barajas Airport",              "Madrid"),
    ("BCN", "El Prat Airport",              "Barcelona"),
    ("AMS", "Amsterdam Airport Schiphol",   "Amsterdam"),
    ("FRA", "Frankfurt Airport",            "Frankfurt"),
    ("LHR", "Heathrow Airport",             "London"),
    ("TUN", "Tunis-Carthage Airport",       "Tunis"),
    ("CMN", "Mohammed V Airport",           "Casablanca"),
    ("CAI", "Cairo International Airport",  "Cairo"),
    ("DXB", "Dubai International Airport",  "Dubai"),
    ("IST", "Istanbul Airport",             "Istanbul"),
    ("TXL", "Berlin Tegel Airport",         "Berlin"),
    ("MXP", "Malpensa Airport",             "Milan"),
]

# ─────────────────────────────────────────────────────────────────────────────
# ALGERIAN AIRLINES
# ─────────────────────────────────────────────────────────────────────────────
AIRLINES = [
    {"name": "Air Algérie",       "iata": "AH",  "icao": "DAH"},
    {"name": "Tassili Airlines",  "iata": "SF",  "icao": "DTH"},
    {"name": "Antinea Airlines",  "iata": "OH",  "icao": "DJA"},
]

# ─────────────────────────────────────────────────────────────────────────────
# AIRCRAFT — real types operated in Algeria
# ─────────────────────────────────────────────────────────────────────────────
AIRCRAFT_FLEET = [
    # (aircraft_type,       total_capacity, manufacturer,   typical_routes)
    ("Boeing 737-800",      162,  "Boeing",  "domestic+intl"),
    ("Boeing 737-600",      100,  "Boeing",  "domestic"),
    ("Boeing 737 MAX 8",    174,  "Boeing",  "domestic+intl"),
    ("ATR 72-600",           70,  "ATR",     "domestic"),
    ("ATR 42-600",           48,  "ATR",     "domestic_short"),
    ("Airbus A330-200",     266,  "Airbus",  "intl"),
    ("Airbus A330-900neo",  296,  "Airbus",  "intl"),
    ("De Havilland DHC-8",   37,  "De Havilland", "domestic_short"),
]

# ─────────────────────────────────────────────────────────────────────────────
# CABIN CLASSES
# ─────────────────────────────────────────────────────────────────────────────
CABINS = [
    (1, "Economy"),
    (2, "Business"),
]

# ─────────────────────────────────────────────────────────────────────────────
# ANCILLARY SERVICES
# ─────────────────────────────────────────────────────────────────────────────
SERVICES = [
    (1,  "Extra Checked Baggage 23kg",  "Baggage"),
    (2,  "Extra Checked Baggage 32kg",  "Baggage"),
    (3,  "Sports Equipment",            "Baggage"),
    (4,  "Standard Meal",               "Catering"),
    (5,  "Halal Meal",                  "Catering"),
    (6,  "Vegetarian Meal",             "Catering"),
    (7,  "Seat Selection - Window",     "Seat"),
    (8,  "Seat Selection - Extra Leg",  "Seat"),
    (9,  "Priority Boarding",           "Service"),
    (10, "Travel Insurance",            "Insurance"),
    (11, "Airport Transfer",            "Ground"),
    (12, "In-Flight Wi-Fi",             "Connectivity"),
]

# Service prices (DZD)
SERVICE_PRICES = {
    1: 3500,   # Extra bag 23kg
    2: 5000,   # Extra bag 32kg
    3: 6500,   # Sports equipment
    4: 1200,   # Standard meal
    5: 1200,   # Halal meal
    6: 1200,   # Vegetarian meal
    7: 800,    # Window seat
    8: 1500,   # Extra legroom
    9: 2000,   # Priority boarding
    10: 4500,  # Travel insurance
    11: 3000,  # Airport transfer
    12: 2500,  # Wi-Fi
}

# ─────────────────────────────────────────────────────────────────────────────
# CUSTOMER SEGMENTS & COUNTRIES
# ─────────────────────────────────────────────────────────────────────────────
CUSTOMER_COUNTRIES_WEIGHTS = [
    ("Algeria",  50),
    ("France",   20),
    ("Morocco",   5),
    ("Tunisia",   4),
    ("Spain",     3),
    ("Italy",     3),
    ("Germany",   2),
    ("UK",        2),
    ("UAE",       2),
    ("Turkey",    2),
    ("Egypt",     2),
    ("Other",     5),
]

CUSTOMER_SEGMENTS = [
    ("Leisure",   60),
    ("Business",  25),
    ("Student",   10),
    ("VFR",        5),   # Visiting Friends and Relatives
]

def weighted_choice(choices):
    """Choose an item from (value, weight) list."""
    total = sum(w for _, w in choices)
    r = random.uniform(0, total)
    cumulative = 0
    for value, weight in choices:
        cumulative += weight
        if r <= cumulative:
            return value
    return choices[-1][0]


# ─────────────────────────────────────────────────────────────────────────────
# ROUTE DISTANCES (km) — approximate great-circle distances
# ─────────────────────────────────────────────────────────────────────────────
def estimate_distance(iata_from: str, iata_to: str) -> int:
    """Rough distance estimate based on known airport positions."""
    # Lat/Lon lookup for Algerian airports
    coords = {
        "ALG": (36.69, 3.22),  "ORN": (35.62, -0.62), "CZL": (36.28, 6.62),
        "AAE": (36.82, 7.81),  "GHA": (32.38, 3.79),  "HME": (31.67, 6.14),
        "BJA": (36.71, 5.07),  "QSF": (36.18, 5.32),  "TLM": (35.02, -1.45),
        "OGX": (31.92, 5.41),  "GJL": (36.80, 5.87),  "TID": (35.34, 1.46),
        "BSK": (34.79, 5.74),  "TMR": (22.81, 5.45),  "INZ": (27.25, 2.51),
        "AZR": (27.84, -0.19), "TIN": (27.70, -8.17), "ELG": (30.57, 2.86),
        "LOO": (33.76, 2.93),  "CBH": (31.65, -2.27), "TEE": (35.43, 8.12),
        "BLJ": (35.75, 6.31),  "DJG": (24.29, 9.45),  "VVZ": (26.72, 8.62),
        "IAM": (28.05, 9.64),  "HRM": (32.93, 3.31),  "ELU": (33.51, 6.79),
        "TGR": (33.07, 6.09),  "MUW": (35.21, 0.15),  "EBH": (33.72, 1.09),
        "MZW": (33.53, -0.24), "BUJ": (35.33, 4.21),  "CFK": (36.21, 1.33),
        "QLD": (36.57, 2.81),  "TAF": (35.54, -0.53), "TMX": (29.24, 0.28),
        "QDJ": (34.67, 3.35),  "BMW": (21.38, 0.95),  "BFW": (35.17, -0.59),
        # International
        "CDG": (49.01, 2.55),  "ORY": (48.72, 2.38),  "LYN": (45.73, 5.09),
        "MRS": (43.44, 5.22),  "NCE": (43.66, 7.22),  "TLS": (43.63, 1.37),
        "FCO": (41.80, 12.25), "MAD": (40.47, -3.56), "BCN": (41.29, 2.08),
        "AMS": (52.31, 4.77),  "FRA": (50.04, 8.56),  "LHR": (51.47, -0.46),
        "TUN": (36.85, 10.23), "CMN": (33.37, -7.59), "CAI": (30.12, 31.40),
        "DXB": (25.25, 55.36), "IST": (41.27, 28.74), "TXL": (52.56, 13.29),
        "MXP": (45.63, 8.73),
    }
    if iata_from not in coords or iata_to not in coords:
        return random.randint(300, 3000)
    lat1, lon1 = math.radians(coords[iata_from][0]), math.radians(coords[iata_from][1])
    lat2, lon2 = math.radians(coords[iata_to][0]), math.radians(coords[iata_to][1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return max(100, int(6371 * c))


# ─────────────────────────────────────────────────────────────────────────────
# SEASON HELPER
# ─────────────────────────────────────────────────────────────────────────────
def get_season(month: int) -> str:
    if month in (12, 1, 2):
        return "Winter"
    elif month in (3, 4, 5):
        return "Spring"
    elif month in (6, 7, 8):
        return "Summer"
    else:
        return "Autumn"

def get_day_of_week(d: date) -> str:
    return d.strftime("%A")


# ─────────────────────────────────────────────────────────────────────────────
# SEASONAL LOAD FACTOR  (Ramadan, Summer, Hajj boosts)
# ─────────────────────────────────────────────────────────────────────────────
def seasonal_load_factor(d: date) -> float:
    """Return a base load factor between 0.4 and 0.95 based on season."""
    m = d.month
    # Approximate Ramadan months for 2019-2023 (varies yearly)
    ramadan_months = {2019: 5, 2020: 4, 2021: 4, 2022: 4, 2023: 3}
    base = 0.65
    # Summer peak (July/August)
    if m in (7, 8):
        base = 0.88
    # Ramadan / Eid peak
    elif m == ramadan_months.get(d.year, 99):
        base = 0.91
    # Hajj season (Dhul Hijja — roughly July/August each year)
    elif m in (6, 7):
        base = 0.82
    # Winter — lower demand on domestic
    elif m in (12, 1, 2):
        base = 0.58
    # Spring
    elif m in (3, 4, 5):
        base = 0.70
    # Random variance ±8%
    return min(0.99, max(0.30, base + random.uniform(-0.08, 0.08)))


# ─────────────────────────────────────────────────────────────────────────────
# FARE PRICING MODEL  (DZD)
# ─────────────────────────────────────────────────────────────────────────────
BASE_FARE_PER_KM = {
    "Economy":  12,   # DZD per km
    "Business": 32,   # DZD per km
}

def calc_fare(distance: int, cabin: str, load_factor: float) -> float:
    """Dynamic fare: base + surge pricing when load is high."""
    base = distance * BASE_FARE_PER_KM[cabin]
    # Surge: +30% when LF > 85%, +15% when LF > 75%
    surge = 1.0
    if load_factor > 0.85:
        surge = 1.30
    elif load_factor > 0.75:
        surge = 1.15
    # Add some randomness ±10%
    fare = base * surge * random.uniform(0.90, 1.10)
    return round(max(2000, fare), 2)


# ─────────────────────────────────────────────────────────────────────────────
# BULK INSERT HELPER
# ─────────────────────────────────────────────────────────────────────────────
def bulk_insert(cur, table: str, columns: List[str], records: List[tuple], pk: str):
    if not records:
        return
    col_str = ", ".join(columns)
    update_cols = [c for c in columns if c != pk]
    if update_cols:
        update_set = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
        conflict = f"DO UPDATE SET {update_set}"
    else:
        conflict = "DO NOTHING"
    sql = (
        f"INSERT INTO {table} ({col_str}) VALUES %s "
        f"ON CONFLICT ({pk}) {conflict}"
    )
    extras.execute_values(cur, sql, records, page_size=5000)


# ─────────────────────────────────────────────────────────────────────────────
# DIMENSION GENERATORS
# ─────────────────────────────────────────────────────────────────────────────
def generate_dim_date(start_year: int, end_year: int) -> List[tuple]:
    print(f"  Generating dim_date ({start_year}–{end_year})...")
    records = []
    d = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    while d <= end:
        date_id = int(d.strftime("%Y%m%d"))
        records.append((
            date_id, d, d.day, d.month, d.year,
            get_day_of_week(d), get_season(d.month)
        ))
        d += timedelta(days=1)
    return records


def generate_dim_route(all_airports) -> Tuple[List[tuple], dict]:
    """
    Build a realistic route network:
    - All major Algerian hubs to all other Algerian airports
    - Hub (ALG/ORN/CZL) to all international airports
    Returns (records, route_map) where route_map[(orig,dest)] = route_id
    """
    print("  Generating dim_route...")
    records = []
    route_map = {}
    route_id = 1

    algerian_codes = [a[0] for a in all_airports if a[0] not in [
        "CDG","ORY","LYN","MRS","NCE","TLS","FCO","MAD","BCN",
        "AMS","FRA","LHR","TUN","CMN","CAI","DXB","IST","TXL","MXP"
    ]]
    intl_codes = [
        "CDG","ORY","LYN","MRS","NCE","TLS","FCO","MAD","BCN",
        "AMS","FRA","LHR","TUN","CMN","CAI","DXB","IST","TXL","MXP"
    ]
    # Domestic hubs — fly to everywhere
    hubs = ["ALG", "ORN", "CZL", "AAE"]
    # Non-hub Algerian airports only fly to hubs
    non_hubs = [c for c in algerian_codes if c not in hubs]

    seen = set()
    def add_route(orig, dest):
        nonlocal route_id
        key = tuple(sorted([orig, dest]))
        if key in seen:
            return
        seen.add(key)
        dist = estimate_distance(orig, dest)
        records.append((route_id, orig, dest, dist))
        route_map[(orig, dest)] = route_id
        route_map[(dest, orig)] = route_id  # bidirectional same ID
        route_id += 1

    # Hub ↔ all domestic
    for hub in hubs:
        for code in algerian_codes:
            if code != hub:
                add_route(hub, code)

    # Hub ↔ all international
    for hub in ["ALG", "ORN", "CZL"]:
        for intl in intl_codes:
            add_route(hub, intl)

    # Non-hub ↔ non-hub (limited pairs, regional connectivity)
    regional_pairs = [
        ("OGX", "HME"), ("OGX", "GHA"), ("GHA", "LOO"),
        ("ELG", "GHA"), ("TMR", "INZ"), ("TMR", "AZR"),
        ("TGR", "ELU"), ("TGR", "OGX"),
    ]
    for o, d in regional_pairs:
        add_route(o, d)

    return records, route_map


def generate_dim_aircraft() -> Tuple[List[tuple], List[dict]]:
    print("  Generating dim_aircraft...")
    records = []
    fleet = []
    for i, (ac_type, cap, mfr, route_type) in enumerate(AIRCRAFT_FLEET, start=1):
        records.append((i, ac_type, cap, mfr))
        fleet.append({"id": i, "type": ac_type, "capacity": cap,
                      "manufacturer": mfr, "route_type": route_type})
    return records, fleet


def generate_dim_cabin() -> List[tuple]:
    return [(cid, cname) for cid, cname in CABINS]


def generate_dim_service() -> List[tuple]:
    return [(sid, sname, cat) for sid, sname, cat in SERVICES]


def generate_dim_customer(n: int) -> List[tuple]:
    print(f"  Generating {n:,} customers...")
    records = []
    for customer_id in range(1, n + 1):
        country  = weighted_choice(CUSTOMER_COUNTRIES_WEIGHTS)
        segment  = weighted_choice(CUSTOMER_SEGMENTS)
        records.append((customer_id, country, segment))
    return records


# ─────────────────────────────────────────────────────────────────────────────
# FACT TABLE GENERATORS
# ─────────────────────────────────────────────────────────────────────────────
def generate_facts(
    start_year: int,
    end_year: int,
    route_records: List[tuple],
    route_map: dict,
    fleet: List[dict],
    n_customers: int,
    target_booking_rows: int,
):
    """
    Generator that yields batches of (flight_perf, bookings, ancillary).
    We iterate day-by-day, simulating a realistic flight schedule.
    """
    # Build route lookup: route_id → (orig, dest, distance)
    routes = {r[0]: r for r in route_records}
    route_ids = list(routes.keys())

    # International vs domestic route IDs
    intl_codes = {
        "CDG","ORY","LYN","MRS","NCE","TLS","FCO","MAD","BCN",
        "AMS","FRA","LHR","TUN","CMN","CAI","DXB","IST","TXL","MXP"
    }
    def is_intl(route_id):
        r = routes[route_id]
        return r[1] in intl_codes or r[2] in intl_codes

    # Daily flight schedule: ~60-80 flights/day on domestic, ~8-12 international
    total_days = (date(end_year, 12, 31) - date(start_year, 1, 1)).days + 1
    approx_flights_per_day = max(1, target_booking_rows // (total_days * 80))

    flight_id   = 1
    booking_id  = 1
    sale_id     = 1

    flight_batch   = []
    booking_batch  = []
    ancillary_batch = []

    BATCH_SIZE = 5000

    d = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    total_bookings = 0

    while d <= end and (target_booking_rows == 0 or total_bookings < target_booking_rows):
        date_id = int(d.strftime("%Y%m%d"))
        lf_base = seasonal_load_factor(d)

        # Number of domestic flights today (more on weekends/holidays)
        is_peak_day = d.weekday() in (4, 5) or d.month in (7, 8)  # Thu/Fri or summer
        n_domestic = random.randint(55, 80) if is_peak_day else random.randint(35, 60)
        n_intl     = random.randint(8, 14)  if is_peak_day else random.randint(5, 10)

        domestic_routes = [r for r in route_ids if not is_intl(r)]
        intl_routes     = [r for r in route_ids if is_intl(r)]

        today_routes = (
            random.choices(domestic_routes, k=min(n_domestic, len(domestic_routes))) +
            random.choices(intl_routes,     k=min(n_intl,     len(intl_routes)))
        )

        for route_id in today_routes:
            _, orig, dest, distance = routes[route_id]
            intl = is_intl(route_id)

            # Choose appropriate aircraft
            if intl:
                candidates = [f for f in fleet if "intl" in f["route_type"]]
            elif distance < 400:
                candidates = [f for f in fleet if f["capacity"] < 100]
            else:
                candidates = [f for f in fleet if f["capacity"] >= 70]
            aircraft = random.choice(candidates) if candidates else random.choice(fleet)

            capacity  = aircraft["capacity"]
            lf        = lf_base + random.uniform(-0.05, 0.05)
            lf        = min(0.99, max(0.25, lf))
            seats_sold = max(1, int(capacity * lf))

            # Revenue = sum of fares we'll create below
            # Build cabin split: Business ~10% of seats on intl, ~5% domestic
            biz_pct   = 0.10 if intl else 0.05
            biz_seats = max(0, int(seats_sold * biz_pct))
            eco_seats = seats_sold - biz_seats

            # Estimate total revenue from fares
            eco_fare = calc_fare(distance, "Economy",  lf)
            biz_fare = calc_fare(distance, "Business", lf)
            total_revenue = round(eco_seats * eco_fare + biz_seats * biz_fare, 2)

            flight_status = random.choices(
                ["Completed", "Completed", "Completed", "Delayed", "Cancelled"],
                weights=[70, 70, 70, 15, 5]
            )[0]

            flight_batch.append((
                flight_id, date_id, route_id, aircraft["id"],
                seats_sold, capacity, round(lf, 4),
                flight_status, total_revenue
            ))

            # ── BOOKINGS ────────────────────────────────────────────────────
            # Booking dates: spread over the 60 days before flight
            for cabin_id, cabin_name in CABINS:
                n_seats = biz_seats if cabin_id == 2 else eco_seats
                if n_seats <= 0:
                    continue
                fare = biz_fare if cabin_id == 2 else eco_fare

                for _ in range(n_seats):
                    customer_id = random.randint(1, n_customers)
                    days_before  = random.randint(0, 60)
                    booking_date = d - timedelta(days=days_before)
                    if booking_date.year < start_year:
                        booking_date = date(start_year, 1, 1)
                    booking_date_id = int(booking_date.strftime("%Y%m%d"))

                    booking_batch.append((
                        booking_id, flight_id, date_id, booking_date_id,
                        customer_id, cabin_id,
                        1,                      # seats_booked (individual)
                        round(fare * random.uniform(0.92, 1.08), 2)  # slight variation
                    ))

                    # ── ANCILLARY SALES ─────────────────────────────────────
                    # ~60% of passengers buy at least 1 ancillary service
                    if random.random() < 0.60:
                        n_services = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
                        # Baggage most likely, then meal, then seat selection
                        service_probs = [
                            (1, 25), (2, 10), (3, 5),    # Baggage
                            (4, 30), (5, 20), (6, 8),    # Catering
                            (7, 20), (8, 15),            # Seat
                            (9, 12), (10, 10),           # Service / Insurance
                            (11, 5), (12, 8),            # Ground / Wi-Fi
                        ]
                        chosen_services = random.sample(
                            [sid for sid, _ in service_probs],
                            k=min(n_services, len(service_probs))
                        )
                        for svc_id in chosen_services:
                            qty = random.randint(1, 2)
                            price = SERVICE_PRICES.get(svc_id, 1500) * qty
                            ancillary_batch.append((
                                sale_id, booking_id, svc_id, date_id,
                                qty, float(price)
                            ))
                            sale_id += 1

                    booking_id    += 1
                    total_bookings += 1

            flight_id += 1

            # Flush batches when large enough
            if len(booking_batch) >= BATCH_SIZE:
                yield flight_batch, booking_batch, ancillary_batch
                flight_batch   = []
                booking_batch  = []
                ancillary_batch = []

        d += timedelta(days=1)

    # Flush remainder
    if flight_batch or booking_batch or ancillary_batch:
        yield flight_batch, booking_batch, ancillary_batch


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Generate realistic Algerian airline data warehouse data."
    )
    parser.add_argument("--start",    type=int, default=2019,
                        help="Start year (default: 2019)")
    parser.add_argument("--end",      type=int, default=2023,
                        help="End year inclusive (default: 2023)")
    parser.add_argument("--customers", type=int, default=200_000,
                        help="Number of unique customers (default: 200 000)")
    parser.add_argument("--rows",      type=int, default=0,
                        help="Target booking rows; 0 = run full date range (default: 0)")
    args = parser.parse_args()

    print("=" * 60)
    print("  Algerian Airline DW -- Realistic Data Generator")
    print("=" * 60)
    print(f"  Period    : {args.start} – {args.end}")
    print(f"  Customers : {args.customers:,}")
    print(f"  Target rows: {'unlimited' if args.rows == 0 else f'{args.rows:,}'}")
    print()

    all_airports = ALGERIA_AIRPORTS + INTERNATIONAL_AIRPORTS

    # ── 1. Generate dimension data ─────────────────────────────────────────
    print("[1/6] Generating dimension tables...")
    dim_date_records   = generate_dim_date(args.start, args.end)
    route_records, route_map = generate_dim_route(all_airports)
    aircraft_records, fleet  = generate_dim_aircraft()
    cabin_records    = generate_dim_cabin()
    service_records  = generate_dim_service()
    customer_records = generate_dim_customer(args.customers)

    # ── 2. Insert dimensions ───────────────────────────────────────────────
    print("\n[2/6] Inserting dimension tables into PostgreSQL...")
    t0 = time.time()
    try:
        conn = get_connection()
        conn.autocommit = False
        cur = conn.cursor()

        print(f"  -> dim_date         : {len(dim_date_records):>8,} rows")
        bulk_insert(cur, "dim_date",
                    ["date_id","full_date","day","month","year","day_of_week","season"],
                    dim_date_records, "date_id")

        print(f"  -> dim_route        : {len(route_records):>8,} rows")
        bulk_insert(cur, "dim_route",
                    ["route_id","origin_airport","destination_airport","distance"],
                    route_records, "route_id")

        print(f"  -> dim_aircraft     : {len(aircraft_records):>8,} rows")
        bulk_insert(cur, "dim_aircraft",
                    ["aircraft_id","aircraft_type","total_capacity","manufacturer"],
                    aircraft_records, "aircraft_id")

        print(f"  -> dim_cabin        : {len(cabin_records):>8,} rows")
        bulk_insert(cur, "dim_cabin",
                    ["cabin_id","cabin_class"],
                    cabin_records, "cabin_id")

        print(f"  -> dim_service      : {len(service_records):>8,} rows")
        bulk_insert(cur, "dim_service",
                    ["service_id","service_name","category"],
                    service_records, "service_id")

        print(f"  -> dim_customer     : {len(customer_records):>8,} rows")
        # Insert customers in chunks to avoid huge single transaction
        CHUNK = 50_000
        for i in range(0, len(customer_records), CHUNK):
            bulk_insert(cur, "dim_customer",
                        ["customer_id","country","segment"],
                        customer_records[i:i+CHUNK], "customer_id")
        
        conn.commit()
        print(f"  [OK] Dimensions committed  ({time.time()-t0:.1f}s)")

    except Exception as e:
        conn.rollback()
        print(f"  [ERROR] Inserting dimensions: {e}")
        cur.close()
        conn.close()
        sys.exit(1)

    # ── 3. Generate & insert fact tables ──────────────────────────────────
    print("\n[3/6] Generating & inserting fact tables (this may take a while)...")
    total_flights  = 0
    total_bookings = 0
    total_ancillary = 0
    batch_num = 0
    t1 = time.time()

    try:
        for flight_batch, booking_batch, ancillary_batch in generate_facts(
            args.start, args.end,
            route_records, route_map, fleet,
            args.customers, args.rows
        ):
            batch_num += 1

            if flight_batch:
                bulk_insert(
                    cur, "fact_flight_performance",
                    ["flight_id","date_id","route_id","aircraft_id",
                     "seats_sold","total_capacity","load_factor","flight_status","revenue"],
                    flight_batch, "flight_id"
                )
                total_flights += len(flight_batch)

            if booking_batch:
                bulk_insert(
                    cur, "fact_booking",
                    ["booking_id","flight_id","date_id","booking_date_id",
                     "customer_id","cabin_id","seats_booked","fare_paid"],
                    booking_batch, "booking_id"
                )
                total_bookings += len(booking_batch)

            if ancillary_batch:
                bulk_insert(
                    cur, "fact_ancillary_sales",
                    ["sale_id","booking_id","service_id","date_id","quantity","total_price"],
                    ancillary_batch, "sale_id"
                )
                total_ancillary += len(ancillary_batch)

            conn.commit()

            elapsed = time.time() - t1
            rate    = total_bookings / elapsed if elapsed > 0 else 0
            print(
                f"  Batch {batch_num:>4} | "
                f"Flights: {total_flights:>7,} | "
                f"Bookings: {total_bookings:>8,} | "
                f"Ancillary: {total_ancillary:>8,} | "
                f"{rate:>6,.0f} rows/s        ",
                end="\r", flush=True
            )

        print()  # newline after \r progress

    except Exception as e:
        conn.rollback()
        print(f"\n  [ERROR] Inserting facts: {e}")
        import traceback; traceback.print_exc()
        cur.close()
        conn.close()
        sys.exit(1)

    cur.close()
    conn.close()

    # ── 4. Summary ─────────────────────────────────────────────────────────
    total_elapsed = time.time() - t0
    print()
    print("=" * 60)
    print("  [DONE] DATA GENERATION COMPLETE")
    print("=" * 60)
    print(f"  dim_date            : {len(dim_date_records):>10,} rows")
    print(f"  dim_route           : {len(route_records):>10,} rows")
    print(f"  dim_aircraft        : {len(aircraft_records):>10,} rows")
    print(f"  dim_cabin           : {len(cabin_records):>10,} rows")
    print(f"  dim_service         : {len(service_records):>10,} rows")
    print(f"  dim_customer        : {len(customer_records):>10,} rows")
    print(f"  fact_flight_perf    : {total_flights:>10,} rows")
    print(f"  fact_booking        : {total_bookings:>10,} rows")
    print(f"  fact_ancillary_sales: {total_ancillary:>10,} rows")
    print(f"  Total time          : {total_elapsed:.1f}s")
    print("=" * 60)


if __name__ == "__main__":
    # Fix Windows console encoding
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    random.seed(42)   # reproducible results
    main()
