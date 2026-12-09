"""Ozone peak-season metric (WHO 2021 guideline): the highest six-consecutive-month mean of the monthly means of the daily
maximum 8-hour mean (MDA8). Shared by the hourly archive fetchers (fetch_quotsoft.py, fetch_airkorea.py,
fetch_moenv_hist.py), so every network is reduced the same way.

  MDA8:     the 8-hour running means of one calendar day that end at 07:00-23:00 (17 windows), each with >= 6 valid hours;
            the day counts when >= 13 of the 17 windows are valid (75 %), and its MDA8 is their maximum.
  monthly:  mean of the valid days, when the month has >= 15 of them.
  peak:     the highest mean of 6 consecutive months within the calendar year (Jan-Jun ... Jul-Dec), all 6 valid. Months do
            not wrap into the next year, so the northern-hemisphere summer season is always inside one year.
Units are whatever the hourly values are (the callers convert to µg/m³ at 20 °C).
"""
import math


def mda8(hours):
    """hours: 24 values for 00-23 (None = missing) -> the day's MDA8, or None."""
    best = None; ok = 0
    for e in range(7, 24):
        w = [h for h in hours[e - 7:e + 1] if h is not None]
        if len(w) >= 6:
            m = sum(w) / len(w); ok += 1
            best = m if best is None or m > best else best
    return best if ok >= 13 else None


class Peak:
    """Collect MDA8 per station and month; .result() -> {station: (peak, valid_days)}."""
    def __init__(self): self.m = {}

    def add(self, st, month, v):
        if v is None: return
        a = self.m.setdefault(st, [[0.0, 0] for _ in range(12)]); a[month - 1][0] += v; a[month - 1][1] += 1

    def result(self):
        out = {}
        for st, a in self.m.items():
            mm = [s / n if n >= 15 else None for s, n in a]
            best = None
            for i in range(7):
                w = mm[i:i + 6]
                if all(x is not None for x in w):
                    v = sum(w) / 6; best = v if best is None or v > best else best
            if best is not None: out[st] = (round(best, 2), sum(n for _, n in a))
        return out
