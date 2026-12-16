#!/usr/bin/env python3
"""flightcache - consultas de vuelos con cache obligatoria.

Disenado para que un agente lo use en vez de scrapear a mano:
- el cache vive en un solo SQLite (prices.db, junto a este script)
- el barrido usa el date-grid: 1 request por rango, no 1 por fecha
- la salida es compacta por defecto: mejor(es), peor y un resumen del resto
- rechaza rangos demasiado grandes en vez de quemar la cuota

Subcomandos:
  rates                                   tipos de cambio (cache 6h)
  sweep  ORIGIN DEST SINCE UNTIL [...]    precios de un rango
  detail ORIGIN DEST DATE [...]           vuelos de un dia
  cache                                   que hay guardado
  purge   [--older-than HOURS]            limpia cache

Ejemplos:
  ./flightcache.py sweep SCL CUZ 2027-01-01 2027-01-07
  ./flightcache.py sweep SCL CUZ 2027-01-01 2027-01-07 --bags 1 --json
  ./flightcache.py detail SCL CUZ 2027-01-06
"""
from __future__ import annotations

import argparse
import json
import random
import sqlite3
import statistics
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DB = Path(__file__).with_name("prices.db")
TTL_HOURS = 12
MAX_DAYS = 21          # rango maximo por barrido
MAX_ROWS = 3           # cuantas fechas baratas se muestran
MAX_FAILS = 4


# ------------------------------------------------------------------ cache
def db() -> sqlite3.Connection:
    con = sqlite3.connect(DB)
    con.execute(
        """CREATE TABLE IF NOT EXISTS prices(
             origin TEXT, dest TEXT, date TEXT, bags INTEGER, stops TEXT,
             currency TEXT, price REAL, kind TEXT, fetched_at TEXT,
             PRIMARY KEY(origin,dest,date,bags,stops,currency))"""
    )
    con.execute(
        """CREATE TABLE IF NOT EXISTS flights(
             origin TEXT, dest TEXT, date TEXT, bags INTEGER, stops TEXT,
             currency TEXT, price REAL, airline TEXT, flight_no TEXT,
             dep TEXT, arr TEXT, duration INTEGER, fetched_at TEXT,
             PRIMARY KEY(origin,dest,date,bags,stops,currency,flight_no))"""
    )
    con.execute("CREATE TABLE IF NOT EXISTS rates(k TEXT PRIMARY KEY, v REAL, fetched_at TEXT)")
    return con


def _fresh(ts: str, hours: int = TTL_HOURS) -> bool:
    return (datetime.now(timezone.utc) - datetime.fromisoformat(ts)) < timedelta(hours=hours)


def cache_get(origin, dest, date, bags, stops, currency):
    row = db().execute(
        "SELECT price, fetched_at FROM prices WHERE origin=? AND dest=? AND date=?"
        " AND bags=? AND stops=? AND currency=?",
        (origin, dest, date, bags, stops, currency),
    ).fetchone()
    if row and _fresh(row[1]):
        return row[0]
    return None


def cache_put(origin, dest, date, bags, stops, currency, price, kind):
    con = db()
    con.execute(
        "INSERT OR REPLACE INTO prices(origin,dest,date,bags,stops,currency,"
        "price,kind,fetched_at) VALUES(?,?,?,?,?,?,?,?,?)",
        (origin, dest, date, bags, stops, currency, price, kind,
         datetime.now(timezone.utc).isoformat()),
    )
    con.commit()


# ------------------------------------------------------------------ fetch
class Blocked(RuntimeError):
    pass


class Breaker:
    """Corta a los N fallos seguidos en vez de insistir y empeorar el bloqueo."""

    def __init__(self) -> None:
        self.fails = 0

    def ok(self) -> None:
        self.fails = 0

    def fail(self) -> None:
        self.fails += 1
        if self.fails >= MAX_FAILS:
            raise Blocked(
                "Google esta bloqueando esta IP. No reintentes en bucle: "
                "informa al usuario y espera unos minutos o usa otra fuente."
            )


def _fli():
    try:
        from fli.models.airport import Airport  # noqa: F401
    except ImportError:  # pragma: no cover
        sys.exit(
            "Falta la dependencia 'fli'. Ejecuta una vez:\n"
            f"  cd {Path(__file__).parent.parent} && ./scripts/setup.sh"
        )
    from fli.models.airport import Airport
    from fli.models.google_flights.base import (
        BagsFilter, FlightSegment, MaxStops, PassengerInfo, SeatType, SortBy,
        TripType,
    )
    from fli.models.google_flights.dates import DateSearchFilters
    from fli.models.google_flights.flights import FlightSearchFilters
    from fli.search import SearchDates, SearchFlights
    return dict(
        Airport=Airport, BagsFilter=BagsFilter, FlightSegment=FlightSegment,
        MaxStops=MaxStops, PassengerInfo=PassengerInfo, SeatType=SeatType,
        SortBy=SortBy, TripType=TripType, DateSearchFilters=DateSearchFilters,
        FlightSearchFilters=FlightSearchFilters, SearchDates=SearchDates,
        SearchFlights=SearchFlights,
    )


STOPS = {"NON_STOP": "NON_STOP", "ONE": "ONE_STOP_OR_FEWER", "ANY": "ANY"}


def sweep(origin, dest, since, until, bags=0, stops="NON_STOP", currency="CLP",
          force=False, retries=3):
    """{fecha: precio} para todo el rango. Usa cache; completa con 1 request."""
    dates = _daterange(since, until)
    got = {}
    missing = []
    for d in dates:
        p = None if force else cache_get(origin, dest, d, bags, stops, currency)
        (got.__setitem__(d, p) if p is not None else missing.append(d))

    if missing:
        f = _fli()
        br = Breaker()
        maxstops = getattr(f["MaxStops"], STOPS[stops])
        for attempt in range(retries):
            try:
                filt = f["DateSearchFilters"](
                    trip_type=f["TripType"].ONE_WAY,
                    passenger_info=f["PassengerInfo"](adults=1),
                    flight_segments=[f["FlightSegment"](
                        departure_airport=[[getattr(f["Airport"], origin), 0]],
                        arrival_airport=[[getattr(f["Airport"], dest), 0]],
                        travel_date=missing[0],
                    )],
                    stops=maxstops,
                    seat_type=f["SeatType"].ECONOMY,
                    bags=f["BagsFilter"](checked_bags=bags) if bags else None,
                    from_date=missing[0],
                    to_date=missing[-1],
                )
                res = f["SearchDates"]().search(
                    filt, currency=currency, language="es-419", country="CL") or []
                if res:
                    br.ok()
                    for r in res:
                        d = str(r.date[0])[:10]
                        if d in missing or force:
                            got[d] = float(r.price)
                            cache_put(origin, dest, d, bags, stops, currency,
                                      float(r.price), "grid")
                    break
            except Blocked:
                raise
            except Exception as exc:  # noqa: BLE001
                print(f"  ! sweep: {type(exc).__name__}", file=sys.stderr)
            br.fail()
            time.sleep((2 ** attempt) * 3 + random.uniform(0, 2))
        else:
            raise Blocked("sin respuesta tras varios intentos (posible bloqueo)")

    return dict(sorted(got.items()))


def detail(origin, dest, day_, bags=0, stops="NON_STOP", currency="CLP",
           retries=3, limit=3):
    """Vuelos concretos de un dia, ordenados por precio. Cachea por vuelo."""
    rows = []
    con = db()
    for r in con.execute(
        "SELECT price,airline,flight_no,dep,arr,duration,fetched_at FROM flights"
        " WHERE origin=? AND dest=? AND date=? AND bags=? AND stops=? AND currency=?"
        " ORDER BY price",
        (origin, dest, day_, bags, stops, currency),
    ):
        if _fresh(r[6]) and len(rows) < limit:
            rows.append(dict(price=r[0], airline=r[1], flight_no=r[2], dep=r[3],
                             arr=r[4], duration=r[5]))
    if rows:
        return rows

    f = _fli()
    br = Breaker()
    maxstops = getattr(f["MaxStops"], STOPS[stops])
    for attempt in range(retries):
        try:
            filt = f["FlightSearchFilters"](
                trip_type=f["TripType"].ONE_WAY,
                passenger_info=f["PassengerInfo"](adults=1),
                flight_segments=[f["FlightSegment"](
                    departure_airport=[[getattr(f["Airport"], origin), 0]],
                    arrival_airport=[[getattr(f["Airport"], dest), 0]],
                    travel_date=day_,
                )],
                stops=maxstops,
                seat_type=f["SeatType"].ECONOMY,
                bags=f["BagsFilter"](checked_bags=bags) if bags else None,
                sort_by=f["SortBy"].CHEAPEST,
                show_all_results=True,
            )
            # ojo: pasar top_n a search() devuelve None en esta version de fli
            res = f["SearchFlights"]().search(
                filt, currency=currency, language="es-419", country="CL") or []
        except Blocked:
            raise
        except Exception as exc:  # noqa: BLE001
            print(f"  ! detail: {type(exc).__name__}", file=sys.stderr)
            res = []
        if res:
            br.ok()
            out = []
            for item in res:
                legs = getattr(item, "legs", None)
                price = float(getattr(item, "price", 0) or 0)
                if not legs or price <= 0:
                    # Google a veces lista una aerolinea sin tarifa (Sky en
                    # rutas domesticas). Un 0 no es un precio: se descarta.
                    continue
                L = legs[0]
                al = getattr(item, "primary_airline", None)
                code = (getattr(al, "value", None) if al is not None else None) \
                    or (getattr(al, "name", None) if al is not None else None)
                rec = dict(
                    price=price,
                    airline=str(code or getattr(L.airline, "value", "?")),
                    flight_no=str(L.flight_number),
                    dep=L.departure_datetime.strftime("%Y-%m-%d %H:%M"),
                    arr=L.arrival_datetime.strftime("%H:%M"),
                    duration=L.duration,
                )
                out.append(rec)
                con.execute(
                    "INSERT OR REPLACE INTO flights(origin,dest,date,bags,stops,"
                    "currency,price,airline,flight_no,dep,arr,duration,"
                    "fetched_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (origin, dest, day_, bags, stops, currency, rec["price"],
                     rec["airline"], rec["flight_no"], rec["dep"], rec["arr"],
                     rec["duration"], datetime.now(timezone.utc).isoformat()),
                )
            con.commit()
            return sorted(out, key=lambda r: r["price"])[:limit]
        br.fail()
        time.sleep((2 ** attempt) * 3 + random.uniform(0, 2))
    raise Blocked("sin respuesta al pedir el detalle del dia")


def rates():
    con = db()
    row = con.execute("SELECT v,fetched_at FROM rates WHERE k='usd'").fetchone()
    if row and _fresh(row[1], 6):
        usd = row[0]
    else:
        with urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=20) as r:
            data = json.load(r)
        usd = float(data["rates"]["CLP"])
        con.execute("INSERT OR REPLACE INTO rates VALUES('usd',?,?)",
                    (usd, datetime.now(timezone.utc).isoformat()))
        con.execute("INSERT OR REPLACE INTO rates VALUES('pen',?,?)",
                    (float(data["rates"]["PEN"]), datetime.now(timezone.utc).isoformat()))
        con.commit()
    pen = con.execute("SELECT v FROM rates WHERE k='pen'").fetchone()
    return {"usd_clp": usd, "pen_clp": usd / pen[0] if pen and pen[0] else None}


# ------------------------------------------------------------------ helpers
def _daterange(a: str, b: str) -> list[str]:
    d0 = datetime.strptime(a, "%Y-%m-%d").date()
    d1 = datetime.strptime(b, "%Y-%m-%d").date()
    if d1 < d0:
        sys.exit("la fecha final es anterior a la inicial")
    out = []
    while d0 <= d1:
        out.append(d0.isoformat())
        d0 += timedelta(days=1)
    return out


def _fmt(p: float, cur: str) -> str:
    return f"{p:,.0f} {cur}".replace(",", ".")


def summarize(prices: dict[str, float], cur: str, rows: int = MAX_ROWS) -> dict:
    """Resumen compacto: nunca devuelve la tabla completa."""
    if not prices:
        return {"count": 0}
    items = sorted(prices.items(), key=lambda kv: kv[1])
    best = items[:rows]
    worst = items[-1] if len(items) > rows else None
    rest = [v for _, v in items[rows:-1]] if len(items) > rows + 1 else []
    return {
        "count": len(prices),
        "currency": cur,
        "cheapest": [{"date": d, "price": p} for d, p in best],
        "spread": {
            "min": items[0][1],
            "max": items[-1][1],
            "median": statistics.median([v for _, v in items]),
        },
        "avoid": {"date": worst[0], "price": worst[1]} if worst else None,
        "others_range": {"min": min(rest), "max": max(rest)} if rest else None,
    }


# ------------------------------------------------------------------ cli
def cmd_rates(_a):
    r = rates()
    print(json.dumps(r, indent=1))


def cmd_sweep(a):
    span = (datetime.strptime(a.until, "%Y-%m-%d") -
            datetime.strptime(a.since, "%Y-%m-%d")).days + 1
    if span > a.max_days and not a.force:
        sys.exit(
            f"rango de {span} dias: demasiado grande (maximo {a.max_days}).\n"
            "No lo agrandes: pregunta al usuario que sub-rango le interesa, "
            "o corre varios barridos chicos. Si de verdad quiere el rango "
            "completo, repetir con --force."
        )
    p = sweep(a.origin, a.dest, a.since, a.until, a.bags, a.stops,
              a.currency, a.force)
    s = summarize(p, a.currency, a.rows)
    if a.json:
        print(json.dumps({"origin": a.origin, "dest": a.dest, "since": a.since,
                          "until": a.until, "bags": a.bags, "stops": a.stops,
                          **s}, indent=1))
        return
    if not s["count"]:
        print("sin resultados")
        return
    print(f"\n{a.origin} -> {a.dest} | {a.since}..{a.until} | "
          f"maletas={a.bags} | {s['count']} dias con datos")
    for row in s["cheapest"]:
        print(f"  {row['date']}  {_fmt(row['price'], a.currency)}")
    if s["avoid"]:
        print(f"  evitar  {s['avoid']['date']}  {_fmt(s['avoid']['price'], a.currency)}")
    if s["others_range"]:
        print(f"  resto: {_fmt(s['others_range']['min'], a.currency)} - "
              f"{_fmt(s['others_range']['max'], a.currency)} "
              f"(mediana {_fmt(s['spread']['median'], a.currency)})")


def _short_airline(name: str) -> str:
    """'LATAM Chile' -> 'LATAM'. Solo para que la tabla respire."""
    for suffix in (" Airlines", " Airline", " Chile", " Peru", " Ecuador", " Colombia"):
        name = name.replace(suffix, "")
    return name.strip() or "?"


def cmd_detail(a):
    try:
        rows = detail(a.origin, a.dest, a.date, a.bags, a.stops, a.currency)
    except Blocked as exc:
        sys.exit(f"fuente bloqueada: {exc}")
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    for r in rows:
        print(f"  {_fmt(r['price'], a.currency)}  {_short_airline(r['airline'])} {r['flight_no']}  "
              f"{r['dep'][5:]} -> {r['arr']}  ({r['duration']} min)")


def cmd_cache(_a):
    con = db()
    n = con.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
    m = con.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
    print(f"{n} precios y {m} vuelos en {DB}")
    for row in con.execute(
            "SELECT origin,dest,MIN(date),MAX(date),bags,COUNT(*) FROM prices"
            " GROUP BY origin,dest,bags ORDER BY origin,dest"):
        print(f"  {row[0]}->{row[1]} {row[2]}..{row[3]} maletas={row[4]} ({row[5]})")


def cmd_purge(a):
    con = db()
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=a.older_than)).isoformat()
    p = con.execute("DELETE FROM prices WHERE fetched_at < ?", (cutoff,)).rowcount
    f = con.execute("DELETE FROM flights WHERE fetched_at < ?", (cutoff,)).rowcount
    con.commit()
    print(f"borrados {p} precios y {f} vuelos con mas de {a.older_than}h")


def main():
    ap = argparse.ArgumentParser(description="cache de precios de vuelo")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("rates"); s.set_defaults(fn=cmd_rates)

    s = sub.add_parser("sweep")
    s.add_argument("origin"); s.add_argument("dest")
    s.add_argument("since"); s.add_argument("until")
    s.add_argument("--bags", type=int, default=0)
    s.add_argument("--stops", default="NON_STOP", choices=list(STOPS))
    s.add_argument("--currency", default="CLP")
    s.add_argument("--max-days", type=int, default=MAX_DAYS)
    s.add_argument("--rows", type=int, default=MAX_ROWS)
    s.add_argument("--force", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_sweep)

    s = sub.add_parser("detail")
    s.add_argument("origin"); s.add_argument("dest"); s.add_argument("date")
    s.add_argument("--bags", type=int, default=0)
    s.add_argument("--stops", default="NON_STOP", choices=list(STOPS))
    s.add_argument("--currency", default="CLP")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_detail)

    s = sub.add_parser("cache"); s.set_defaults(fn=cmd_cache)
    s = sub.add_parser("purge")
    s.add_argument("--older-than", type=int, default=TTL_HOURS)
    s.set_defaults(fn=cmd_purge)

    a = ap.parse_args()
    try:
        a.fn(a)
    except Blocked as exc:
        sys.exit(f"fuente bloqueada: {exc}")


if __name__ == "__main__":
    main()
