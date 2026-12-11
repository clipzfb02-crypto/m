"""KB30 check S1: forward DST calendar for the session templates (2026-2028), from the IANA rules only (no market data).

For each year it prints:
  - the US (America/New_York), UK (Europe/London) and Australian (Australia/Sydney) clock-change dates;
  - the US/UK mismatch windows (US on daylight time, UK on standard time) with their length in calendar days and in
    CME trading days (Mon-Fri, holidays ignored);
  - the ET clock time of the London-home window 07:00-10:00 Europe/London and the Tokyo-home window 09:00-13:00
    Asia/Tokyo in each regime;
  - whether each home-zone session boundary falls on the CME bar grid (bars anchored at 18:00 ET, so ET-fixed) for
    1h, 2h and 4h charts in each regime (exact = both boundaries on the grid; E8 B.2 / MATH F-23).
It checks the E8 D.3 statements: "2-3 weeks in March, 1 week around the turn of October/November", "US standard
time is 34% of days", and that a mismatch of the other kind (US standard, UK daylight) never occurs.

Run (from the repository root):
  /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python \
      apex/APEX_KNOWLEDGE_BASE/30_SESSION_RESEARCH/checks/dst_calendar.py \
      > apex/APEX_KNOWLEDGE_BASE/30_SESSION_RESEARCH/checks/dst_calendar.out.txt
"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

NY, LON, TYO, SYD, UTC = (ZoneInfo(z) for z in
                          ("America/New_York", "Europe/London", "Asia/Tokyo", "Australia/Sydney", "UTC"))


def is_dst(tz, d):
    """daylight time at local noon of date d."""
    return bool(datetime(d.year, d.month, d.day, 12, tzinfo=tz).dst())


def changes(tz, year):
    out, prev = [], None
    d = date(year, 1, 1)
    while d.year == year:
        s = is_dst(tz, d)
        if prev is not None and s != prev:
            out.append((d, "on" if s else "off"))
        prev = s
        d += timedelta(days=1)
    return out


def local_in_et(tz, d, hh, mm):
    t = datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz).astimezone(NY)
    return t


def on_grid(t_et, hours):
    """CME grid anchored at 18:00 ET: bar opens at 18:00 + k*hours (ET wall clock)."""
    minutes = (t_et.hour * 60 + t_et.minute - 18 * 60) % (24 * 60)
    return minutes % (hours * 60) == 0


def main():
    print("KB12/30 check S1 - DST calendar 2026-2028 (IANA rules via zoneinfo)\n")
    for year in (2026, 2027, 2028):
        print("== %d" % year)
        for name, tz in (("US", NY), ("UK", LON), ("Sydney", SYD)):
            print("  %-6s clock changes: %s" % (name, ", ".join("%s %s" % (d.isoformat(), k) for d, k in changes(tz, year))))
        d = date(year, 1, 1)
        regimes = {}
        windows, cur = [], None
        while d.year == year:
            us, uk = is_dst(NY, d), is_dst(LON, d)
            key = ("US-DT" if us else "US-ST") + "/" + ("UK-DT" if uk else "UK-ST")
            regimes[key] = regimes.get(key, 0) + 1
            mismatch = us != uk
            if mismatch and cur is None:
                cur = [d, d, key]
            elif mismatch:
                cur[1] = d
            elif cur is not None:
                windows.append(cur)
                cur = None
            d += timedelta(days=1)
        if cur is not None:
            windows.append(cur)
        tot = sum(regimes.values())
        print("  day shares: " + ", ".join("%s %d (%.1f%%)" % (k, v, 100.0 * v / tot) for k, v in sorted(regimes.items())))
        for a, b, key in windows:
            n_cal = (b - a).days + 1
            n_wd = sum(1 for i in range(n_cal) if (a + timedelta(days=i)).weekday() < 5)
            print("  mismatch %s .. %s (%s): %d calendar days, %d weekdays" % (a, b, key, n_cal, n_wd))
        print()

    print("== session boundaries in ET and on the CME grid (18:00 ET anchor), by regime")
    samples = {"US-ST/UK-ST": date(2027, 1, 12), "US-DT/UK-ST (mismatch)": date(2027, 3, 16),
               "US-DT/UK-DT": date(2027, 6, 15)}
    sess = [("London 07:00-10:00 Europe/London", LON, (7, 0), (10, 0)),
            ("Tokyo 09:00-13:00 Asia/Tokyo", TYO, (9, 0), (13, 0)),
            ("NY AM 09:30-12:00 America/New_York", NY, (9, 30), (12, 0)),
            ("NY PM 13:30-16:00 America/New_York", NY, (13, 30), (16, 0))]
    print("%-36s %-24s %-13s %4s %4s %4s %4s" % ("session", "regime", "ET window", "30m", "1h", "2h", "4h"))
    for sname, tz, (h0, m0), (h1, m1) in sess:
        for rname, d in samples.items():
            a, b = local_in_et(tz, d, h0, m0), local_in_et(tz, d, h1, m1)
            flags = ["exact" if (on_grid(a, h) and on_grid(b, h)) else
                     ("EMPTY" if h >= 2 and _empty(a, b, h) else "-") for h in (0.5, 1, 2, 4)]
            print("%-36s %-24s %02d:%02d-%02d:%02d   %5s %5s %5s %5s" % (sname, rname, a.hour, a.minute, b.hour,
                                                                       b.minute, *flags))


def _empty(a, b, hours):
    """True if no CME-grid bar opens inside [a, b) (bar-open membership then gives an empty session)."""
    start = (a.hour * 60 + a.minute - 18 * 60) % (24 * 60)
    end = start + int(((b - a).total_seconds()) // 60)
    step = int(hours * 60)
    k = -(-start // step) * step
    return k >= end


if __name__ == "__main__":
    main()
