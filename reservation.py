#!/usr/bin/env python3
"""Helpers to fetch reservations and compute busy/free time slots.

This module provides small utilities used by the GUI and web front-ends:
- fetch_json(date_yyyymmdd, room_id): download JSON from remote API
- coerce_interval: normalize a raw record into (start_dt, end_dt, title)
- merge_intervals: merge overlapping busy intervals
- compute_free: produce free slots between OPEN_TIME and CLOSE_TIME

The constants below can be adjusted to match the room and opening hours.
"""
import sys
import json
import urllib.request
import urllib.error
import ssl
from datetime import datetime, timedelta, time

BASE = "https://stationg.sic.shibaura-it.ac.jp"

# --- Simple configuration ---
ROOM_ID = "01006Z0001"  # default room identifier
OPEN_TIME = time(9, 0)    # day start for computing free slots
CLOSE_TIME = time(20, 30)  # day end for computing free slots
# Minimum duration for a slot to be considered a 'free' slot
MIN_FREE_DURATION = timedelta(hours=1)
# -------------------------------

def fetch_json(date_yyyymmdd: str, room_id: str):
    """Fetch JSON data for a given date and room id.

    The server uses HTTPS but may expose a certificate that does not validate
    on some environments; for convenience this function uses an SSL context
    that does not verify certificates (this mirrors the original behaviour).
    """
    url = f"{BASE}/facilityreservation/app/reservation/list/roomnoauth/{date_yyyymmdd}/{room_id}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})

    # Create SSL context that does not enforce certificate validation
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
        data = resp.read()
    try:
        return json.loads(data.decode("utf-8"))
    except json.JSONDecodeError:
        print("Response is not valid JSON. Raw content:")
        print(data[:500])
        sys.exit(1)

def parse_time_hhmmss(time_str):
    """Convert HHMMSS (string) to a datetime.time or return None.

    Returns None for invalid/missing values.
    """
    if not time_str or len(time_str) != 6:
        return None
    try:
        hh = int(time_str[0:2])
        mm = int(time_str[2:4])
        ss = int(time_str[4:6])
        return time(hh, mm, ss)
    except (ValueError, IndexError):
        return None

def coerce_interval(rec, day: datetime):
    """Try to extract start/end times from a raw record.

    The remote API stores times as HHMMSS strings in keys like
    "StartTime" and "EndTime". This function returns a tuple
    (start_datetime, end_datetime, title) or None on failure.
    """
    # fields are expected to be StartTime and EndTime as HHMMSS
    start_time_str = rec.get("StartTime")
    end_time_str = rec.get("EndTime")

    if not start_time_str or not end_time_str:
        return None

    start_time = parse_time_hhmmss(start_time_str)
    end_time = parse_time_hhmmss(end_time_str)

    if not start_time or not end_time:
        return None

    # Combine the provided 'day' date with the parsed times
    start_dt = datetime.combine(day.date(), start_time)
    end_dt = datetime.combine(day.date(), end_time)

    # Title may be empty
    title = rec.get("Title", "")

    return (start_dt, end_dt, title)

def merge_intervals(intervals):
    """Merge overlapping intervals.

    Input: list of (start_datetime, end_datetime, meta). Returns merged list.
    """
    if not intervals:
        return []
    ints = sorted(intervals, key=lambda x: x[0])
    merged = [ints[0]]
    for s,e,t in ints[1:]:
        ls, le, lt = merged[-1]
        if s <= le:  # chevauchement
            merged[-1] = (ls, max(le, e), lt if lt else t)
        else:
            merged.append((s,e,t))
    return merged

def compute_free(day: datetime, busy):
    """Compute free slots between OPEN_TIME and CLOSE_TIME by subtracting busy intervals.

    Returns a list of (start_datetime, end_datetime) for free slots that are at
    least MIN_FREE_DURATION long.
    """
    day_open = datetime.combine(day.date(), OPEN_TIME)
    day_close = datetime.combine(day.date(), CLOSE_TIME)
    free = []
    cur = day_open
    for s, e, _ in busy:
        if s > cur:
            free.append((cur, min(s, day_close)))
        cur = max(cur, e)
        if cur >= day_close:
            break
    if cur < day_close:
        free.append((cur, day_close))
    # Filter out too-short intervals
    free = [(s, e) for (s, e) in free if (e - s) >= MIN_FREE_DURATION]
    return free

def print_table_busy(busy):
    """Pretty-print busy intervals to stdout (for CLI use)."""
    print("\n=== BUSY ===")
    if not busy:
        print("(no bookings — room is free)")
        return
    print(f"{'Start':<16} {'End':<16} | Title")
    print("-" * 60)
    for s, e, t in busy:
        print(f"{s.strftime('%H:%M'): <16} {e.strftime('%H:%M'): <16} | {t}")

def print_table_free(free):
    """Pretty-print free intervals to stdout."""
    print("\n=== FREE ===")
    if not free:
        print("(no free slots in the analyzed range)")
        return
    print(f"{'Start':<16} {'End':<16}")
    print("-" * 34)
    for s, e in free:
        print(f"{s.strftime('%H:%M'): <16} {e.strftime('%H:%M'): <16}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 reservation.py YYYYMMDD")
        print("Example: python3 reservation.py 20251106")
        print(f"Room used: {ROOM_ID}")
        sys.exit(1)

    date_yyyymmdd = sys.argv[1]
    room_id = ROOM_ID  # Utilise la constante définie en haut
    
    try:
        day = datetime.strptime(date_yyyymmdd, "%Y%m%d")
    except ValueError:
        print("Invalid date. Expected format: YYYYMMDD (e.g. 20251106).")
        sys.exit(1)

    data = fetch_json(date_yyyymmdd, room_id)

    # Try to normalize the structure (often: list of objects)
    records = data if isinstance(data, list) else data.get("items") or []
    if not isinstance(records, list):
        print("Unexpected response. Contents:")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        sys.exit(1)

    # Try to extract intervals from records
    intervals = []
    for rec in records:
        parsed = coerce_interval(rec, day)
        if parsed:
            intervals.append(parsed)

    # If nothing could be parsed, print a sample to help mapping fields
    if not intervals:
        print("Unable to infer intervals from the response. Sample records:")
        print(json.dumps(records[:3], ensure_ascii=False, indent=2))
        print("\n➡️ Please update 'coerce_interval' to match the API's field names (start/end).")
        sys.exit(1)

    busy = merge_intervals(intervals)
    free = compute_free(day, busy)

    print(f"Room: {room_id}  |  Date: {day.strftime('%Y-%m-%d')}")
    print(f"Analyzed range for 'free': {OPEN_TIME.strftime('%H:%M')}–{CLOSE_TIME.strftime('%H:%M')}")

    print_table_busy(busy)
    print_table_free(free)

if __name__ == "__main__":
    main()