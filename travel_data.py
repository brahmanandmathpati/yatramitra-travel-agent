"""Generates data/travel.json: a fictional Indian travel market (YatraMitra). All data is synthetic.
Run: python travel_data.py

The market is made in three layers, each with its own random seed, so that adding data never changes what was there before:
  1. base     (seed 2026)  the original class market: 10 cities, 15-22 Dec, 2 airlines, a 3A train, 6 hotels per city, weather.
                           Every number the labs and the README quote comes from here, and this layer is never edited.
  2. extend   (seed 2027)  5 more cities, dates up to 31 Dec with holiday fares, a third airline, 2A and 1A train classes,
                           4 more hotels in each old city and 10 in each new one. On the old cities and dates the new options are
                           never a better pick than an old one (pricier fares, and hotels that an old hotel beats), so the
                           stand-in still gives the same answer to every old trip.
  3. details  (seed 2028)  extra fields on every row: flight numbers, times, stops, hotel areas, stars, amenities, weather lows.
                           Prices, seats, ratings and dates are never touched by this layer."""
import json, math, pathlib, random
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "data" / "travel.json"
VERSION = 2                               # bump when the data changes; app.py rebuilds data/travel.json when it differs

BASE_CITIES = {"Delhi": (28.61, 77.21), "Mumbai": (19.08, 72.88), "Bengaluru": (12.97, 77.59), "Chennai": (13.08, 80.27),
               "Hyderabad": (17.39, 78.49), "Kolkata": (22.57, 88.36), "Pune": (18.52, 73.86), "Goa": (15.50, 73.83),
               "Kochi": (9.93, 76.27), "Jaipur": (26.91, 75.79)}
NEW_CITIES = {"Udaipur": (24.59, 73.71), "Varanasi": (25.32, 82.97), "Amritsar": (31.63, 74.87), "Mysuru": (12.30, 76.64),
              "Agra": (27.18, 78.01)}
CITIES = {**BASE_CITIES, **NEW_CITIES}
BASE_DATES = [f"2026-12-{d}" for d in range(15, 23)]
DATES = [f"2026-12-{d}" for d in range(15, 32)]
RAINY = {"Kochi": 45, "Chennai": 40}      # the north-east monsoon; Goa and Mumbai are dry in December
COLD = ("Delhi", "Jaipur", "Udaipur", "Varanasi", "Amritsar", "Agra")
ADJ = ["Royal", "Lotus", "Coastal", "Heritage", "Green", "Sunrise", "Palm", "Pearl", "Maple", "Saffron"]
NOUN = ["Residency", "Inn", "Suites", "Palace", "Retreat", "Stay"]
ADJ2 = ADJ + ["Banyan", "Indigo", "Marigold", "Monsoon", "Silver", "Courtyard", "Riverside", "Jasmine", "Peacock", "Amber"]
NOUN2 = NOUN + ["Haveli", "Lodge", "Grand", "House", "Manor", "Resort"]
REVIEWS = ["Clean rooms and helpful staff.", "Good breakfast, slow lift.", "Great location near the market.",
           "Noisy at night but fair price.", "Lovely view, polite staff.", "Wi-Fi was patchy, rooms were fine."]
REVIEWS2 = REVIEWS + ["Rooftop dinner was the highlight.", "Small rooms, very friendly owners.", "Quiet, leafy and close to the station.",
                      "Pool was cold but the spa was great.", "Check-in took long; the bed was excellent.", "Good value for a family."]
AIRLINES = {"Nilgiri Air": "NA", "Ganga Jet": "GJ", "Konkan Wings": "KW"}
AREAS = {"Delhi": ["Connaught Place", "Karol Bagh", "Aerocity", "Paharganj", "Hauz Khas"],
         "Mumbai": ["Colaba", "Bandra", "Juhu", "Andheri", "Fort"],
         "Bengaluru": ["MG Road", "Indiranagar", "Koramangala", "Whitefield", "Malleswaram"],
         "Chennai": ["T Nagar", "Egmore", "Mylapore", "Besant Nagar", "Guindy"],
         "Hyderabad": ["Banjara Hills", "Hitec City", "Charminar", "Secunderabad", "Jubilee Hills"],
         "Kolkata": ["Park Street", "Salt Lake", "Esplanade", "Ballygunge", "New Town"],
         "Pune": ["Koregaon Park", "Shivajinagar", "Baner", "Viman Nagar", "Deccan"],
         "Goa": ["Calangute", "Panaji", "Palolem", "Anjuna", "Colva"],
         "Kochi": ["Fort Kochi", "Marine Drive", "Edappally", "Mattancherry", "Kakkanad"],
         "Jaipur": ["Old City", "C-Scheme", "Amer Road", "Bani Park", "Malviya Nagar"],
         "Udaipur": ["Lake Pichola", "Fateh Sagar", "Old City", "Hiran Magri", "Ambamata"],
         "Varanasi": ["Assi Ghat", "Dashashwamedh", "Cantonment", "Godowlia", "Sarnath"],
         "Amritsar": ["Golden Temple", "Ranjit Avenue", "Lawrence Road", "Mall Road", "Hall Bazaar"],
         "Mysuru": ["Palace Area", "Jayalakshmipuram", "Chamundi Hill", "Gokulam", "Nazarbad"],
         "Agra": ["Taj Ganj", "Fatehabad Road", "Sadar Bazaar", "Agra Cantt", "Civil Lines"]}
AMENITIES = ["Free Wi-Fi", "Breakfast included", "Swimming pool", "Air conditioning", "Airport shuttle", "Gym", "Spa",
             "Restaurant", "Parking", "Rooftop terrace", "Family rooms", "24-hour front desk"]


def km(a, b):
    (la1, lo1), (la2, lo2) = CITIES[a], CITIES[b]
    p1, p2 = math.radians(la1), math.radians(la2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _base():
    """Layer 1: the original market (seed 2026). Do not edit: every quoted number depends on this exact random sequence."""
    r = random.Random(2026)
    flights, trains, hotels, weather = [], [], [], []
    for o in BASE_CITIES:
        for d in BASE_CITIES:
            if o == d: continue
            dist = km(o, d)
            for date in BASE_DATES:
                for k, airline in enumerate(["Nilgiri Air", "Ganga Jet"]):
                    price = int(round((2200 + 3.1 * dist * r.uniform(0.85, 1.3)) / 50) * 50)
                    seats = 0 if r.random() < 0.12 else r.randint(2, 30)
                    flights.append({"id": f"F{len(flights):05d}", "airline": airline, "origin": o, "destination": d, "date": date,
                                    "depart": f"{r.choice([6, 9, 13, 18, 21]):02d}:00", "price_pp": price, "seats": seats})
                if dist < 1800:
                    price = int(round((250 + 0.9 * dist * r.uniform(0.9, 1.15)) / 10) * 10)
                    trains.append({"id": f"T{len(trains):05d}", "name": f"{o}-{d} Express", "origin": o, "destination": d, "date": date,
                                   "class": "3A", "duration_h": round(dist * 1.25 / 55, 1), "price_pp": price,
                                   "seats": 0 if r.random() < 0.15 else r.randint(2, 40)})
    for c in BASE_CITIES:
        for i in range(6):
            q = r.uniform(0, 1)
            hotels.append({"id": f"H-{c[:3].upper()}-{i}", "city": c, "name": f"{r.choice(ADJ)} {r.choice(NOUN)}",
                           "price_per_night": int(round((1200 + 7800 * q ** 1.4) / 50) * 50),
                           "rating": round(min(4.9, 3.2 + 1.5 * q + r.uniform(-0.2, 0.2)), 1),
                           "review": r.choice(REVIEWS), "full_dates": r.sample(BASE_DATES, r.randint(0, 2))})
        for date in BASE_DATES:
            weather.append({"city": c, "date": date, "rain_prob_pct": min(95, int(r.uniform(0, 40) + RAINY.get(c, 5))),
                            "high_c": int(r.uniform(22, 30) if c not in ("Delhi", "Jaipur") else r.uniform(18, 24))})
    db = {"flights": flights, "trains": trains, "hotels": hotels, "weather": weather}
    # --- planted demo conditions (asserted below) ---
    for f in flights:
        if f["origin"] == "Bengaluru" and f["destination"] == "Kochi" and f["date"] == "2026-12-19": f["seats"] = 0
        if f["origin"] == "Pune" and f["destination"] == "Goa" and f["date"] == "2026-12-18" and f["airline"] == "Nilgiri Air": f["seats"] = 12
        if f["origin"] == "Mumbai" and f["destination"] == "Delhi" and f["date"] == "2026-12-20": f["price_pp"] = 5900 if f["airline"] == "Nilgiri Air" else 6400; f["seats"] = 9
    for t in trains:
        if t["origin"] == "Bengaluru" and t["destination"] == "Kochi" and t["date"] == "2026-12-19": t["seats"] = 20
        if t["origin"] == "Mumbai" and t["destination"] == "Delhi" and t["date"] == "2026-12-20": t["seats"] = 20; t["price_pp"] = 1750
    for h in hotels:
        if h["id"] == "H-DEL-0": h.update(price_per_night=7500, rating=4.9, full_dates=[])
        if h["id"] == "H-DEL-1": h.update(price_per_night=2400, rating=4.0, full_dates=[])
        if h["id"] == "H-DEL-2": h.update(price_per_night=1800, rating=3.6, full_dates=[])
        if h["id"] in ("H-GOA-0", "H-GOA-1", "H-KOC-0", "H-KOC-1"): h["full_dates"] = []
    ok = [f for f in flights if f["origin"] == "Pune" and f["destination"] == "Goa" and f["date"] == "2026-12-18" and f["seats"] > 0]
    assert ok and not any(f["seats"] for f in flights if (f["origin"], f["destination"], f["date"]) == ("Bengaluru", "Kochi", "2026-12-19"))
    return db


def _surge(r, date):
    """Holiday fares: Christmas and New Year cost more and sell out faster. Returns (price factor, extra sell-out chance)."""
    day = int(date[-2:])
    if day in (24, 25, 26): return r.uniform(1.25, 1.5), 0.15
    if day in (30, 31): return r.uniform(1.35, 1.6), 0.2
    if day >= 23: return r.uniform(1.1, 1.25), 0.08
    return 1.0, 0.0


def _extend(db):
    """Layer 2 (seed 2027): more cities, dates, airlines, train classes and hotels, added after the base rows."""
    r = random.Random(2027)
    flights, trains, hotels, weather = db["flights"], db["trains"], db["hotels"], db["weather"]
    old = lambda o, d, date: o in BASE_CITIES and d in BASE_CITIES and date in BASE_DATES
    by_route = {}
    for f in flights: by_route.setdefault((f["origin"], f["destination"], f["date"]), []).append(f)
    base_3a = {(t["origin"], t["destination"], t["date"]): t for t in trains}

    for o in CITIES:
        for d in CITIES:
            if o == d: continue
            dist = km(o, d)
            for date in DATES:
                surge, sold = _surge(r, date)
                if not old(o, d, date):                        # the two original airlines and the 3A train on new routes and dates
                    for airline in ("Nilgiri Air", "Ganga Jet"):
                        price = int(round((2200 + 3.1 * dist * r.uniform(0.85, 1.3)) * surge / 50) * 50)
                        flights.append({"id": f"F{len(flights):05d}", "airline": airline, "origin": o, "destination": d, "date": date,
                                        "depart": f"{r.choice([6, 9, 13, 18, 21]):02d}:00", "price_pp": price,
                                        "seats": 0 if r.random() < 0.12 + sold else r.randint(2, 30)})
                    if dist < 1800:
                        price = int(round((250 + 0.9 * dist * r.uniform(0.9, 1.15)) * min(surge, 1.2) / 10) * 10)
                        base_3a[(o, d, date)] = t = {"id": f"T{len(trains):05d}", "name": f"{o}-{d} Express", "origin": o, "destination": d,
                                                     "date": date, "class": "3A", "duration_h": round(dist * 1.25 / 55, 1), "price_pp": price,
                                                     "seats": 0 if r.random() < 0.15 + sold else r.randint(2, 40)}
                        trains.append(t)
                # a third airline, a little dearer (full service). On old trips it never undercuts an old flight that has seats.
                price = int(round((2600 + 3.4 * dist * r.uniform(0.95, 1.35)) * surge / 50) * 50)
                seats = 0 if r.random() < 0.1 + sold else r.randint(2, 24)
                if old(o, d, date):
                    open_prices = [f["price_pp"] for f in by_route[(o, d, date)] if f["seats"] > 0]
                    if not open_prices: seats = 0                              # keep planted sell-outs sold out
                    else: price = max(price, min(open_prices) + 250)
                flights.append({"id": f"F{len(flights):05d}", "airline": "Konkan Wings", "origin": o, "destination": d, "date": date,
                                "depart": f"{r.choice([7, 11, 15, 17, 20]):02d}:30", "price_pp": price, "seats": seats})
                # 2A and 1A on every route with a train: dearer than 3A, and sold out whenever 3A is (so old fallbacks are unchanged)
                t3 = base_3a.get((o, d, date))
                if t3:
                    for cls, mult, cap in (("2A", r.uniform(1.4, 1.55), 24), ("1A", r.uniform(2.3, 2.6), 10)):
                        trains.append({"id": f"T{len(trains):05d}", "name": t3["name"], "origin": o, "destination": d, "date": date,
                                       "class": cls, "duration_h": t3["duration_h"], "price_pp": int(round(t3["price_pp"] * mult / 10) * 10),
                                       "seats": 0 if t3["seats"] == 0 or r.random() < 0.1 + sold else r.randint(1, cap)})

    def new_hotel(c, i, q):
        return {"id": f"H-{c[:3].upper()}-{i}", "city": c, "name": f"{r.choice(ADJ2)} {r.choice(NOUN2)}",
                "price_per_night": int(round((1100 + 9400 * q ** 1.5) / 50) * 50),
                "rating": round(min(4.9, 3.1 + 1.6 * q + r.uniform(-0.25, 0.25)), 1), "review": r.choice(REVIEWS2), "full_dates": []}

    for c in BASE_CITIES:
        olds = [h for h in hotels if h["city"] == c]
        for h in olds:                                                 # old hotels fill up over the holidays (new dates only)
            h["full_dates"] = h["full_dates"] + sorted(r.sample(DATES[8:], r.randint(0, 3)))
        for i in range(6, 10):
            h = new_hotel(c, i, r.uniform(0, 1))
            # On every old date some old hotel that is open must be cheaper and rated at least as well, so that the new hotel is never
            # the stand-in's pick (best rated within the money left) nor the cheapest (the honest over-budget answer).
            open_on = [[o for o in olds if dt not in o["full_dates"]] for dt in BASE_DATES]
            h["price_per_night"] = max(h["price_per_night"], max(min(o["price_per_night"] for o in op) for op in open_on) + 100)
            cap = min(max(o["rating"] for o in op if o["price_per_night"] < h["price_per_night"]) for op in open_on)
            h["rating"] = min(h["rating"], cap)
            h["full_dates"] = sorted(r.sample(DATES[8:], r.randint(0, 3)))
            hotels.append(h)
    for c in NEW_CITIES:
        for i in range(10):
            h = new_hotel(c, i, r.uniform(0, 1))
            h["full_dates"] = sorted(r.sample(DATES, r.randint(0, 4)))
            hotels.append(h)

    have = {(w["city"], w["date"]) for w in weather}
    for c in CITIES:
        for date in DATES:
            if (c, date) in have: continue
            weather.append({"city": c, "date": date, "rain_prob_pct": min(95, int(r.uniform(0, 40) + RAINY.get(c, 5))),
                            "high_c": int(r.uniform(16, 24) if c in COLD else r.uniform(22, 30))})


def _hhmm(minutes):
    day, m = divmod(int(minutes), 24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}" + (f" +{day}" if day else "")


def _details(db):
    """Layer 3 (seed 2028): descriptive fields. Never changes a price, a seat count, a rating or a date."""
    r = random.Random(2028)
    for f in db["flights"]:
        dist = km(f["origin"], f["destination"])
        stops = 1 if dist > 1500 and r.random() < 0.35 else 0
        dur = int(round((45 + dist / 12.5 + stops * r.uniform(60, 110)) / 5) * 5)
        h, m = map(int, f["depart"].split(":"))
        f.update(flight_no=f"{AIRLINES[f['airline']]} {r.randint(101, 989)}", duration_min=dur, stops=stops,
                 arrive=_hhmm(h * 60 + m + dur), baggage_kg=25 if f["airline"] == "Konkan Wings" else 15)
    numbers = {}
    for t in db["trains"]:
        key = (t["origin"], t["destination"], t["date"])
        if key not in numbers: numbers[key] = (r.randint(12001, 22999), r.choice([5, 7, 16, 19, 21, 22]) * 60 + r.choice([0, 15, 30, 45]))
        no, dep = numbers[key]
        t.update(train_no=str(no), depart=_hhmm(dep), arrive=_hhmm(dep + t["duration_h"] * 60))
    for h in db["hotels"]:
        stars = 5 if h["price_per_night"] >= 7000 else 4 if h["price_per_night"] >= 4000 else 3 if h["price_per_night"] >= 2000 else 2
        n = 3 + stars + r.randint(-1, 1)
        h.update(stars=stars, area=r.choice(AREAS[h["city"]]), distance_km=round(r.uniform(0.3, 9.5), 1),
                 amenities=["Free Wi-Fi"] + r.sample([a for a in AMENITIES if a != "Free Wi-Fi"], n - 1),
                 check_in="12:00" if stars >= 4 else "14:00", check_out="11:00" if stars >= 4 else "10:00")
    for w in db["weather"]:
        cond = ("Showers" if w["rain_prob_pct"] >= 60 else "Cloudy" if w["rain_prob_pct"] >= 35
                else ("Foggy morning" if w["city"] in COLD and r.random() < 0.4 else "Sunny" if r.random() < 0.6 else "Hazy"))
        w.update(low_c=w["high_c"] - r.randint(7, 12) if w["city"] in COLD else w["high_c"] - r.randint(4, 8), condition=cond)


def build():
    db = _base()
    _extend(db)
    _details(db)
    return {"version": VERSION, "cities": sorted(CITIES), "dates": DATES, **db}


if __name__ == "__main__":
    db = build()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(db), encoding="utf-8")
    print("=== Synthetic YatraMitra market written ===")
    print(f"cities {len(db['cities'])}, dates {len(db['dates'])}, flights {len(db['flights'])}, trains {len(db['trains'])}, "
          f"hotels {len(db['hotels'])}, weather rows {len(db['weather'])}")
    print(f"flights sold out: {sum(f['seats'] == 0 for f in db['flights'])} of {len(db['flights'])} ({100 * sum(f['seats'] == 0 for f in db['flights']) / len(db['flights']):.1f}%)")
