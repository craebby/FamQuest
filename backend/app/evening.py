"""Abendmodus: Ab Sonnenuntergang wird die Oberfläche wärmer und gedimmt (weniger Blaulicht), bis
zum Ende des Nachtfensters des Bilderrahmens am Morgen, wenn dessen Nachtmodus an ist, sonst bis
06:00.

Den Sonnenuntergang liefert Open-Meteo mit der Wettervorhersage (aus dem Zwischenspeicher). Ohne
Ort oder ohne Verbindung beginnt der Abend um 19:00. Alles in der Zeitzone der Familie.
"""

import datetime as dt
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from app import weather
from app.models import Family

FALLBACK_START = dt.time(19, 0)
FALLBACK_END = dt.time(6, 0)


@dataclass
class Evening:
    active: bool
    # Ab dann gilt das Gegenteil; das Display fragt dann neu.
    until: dt.datetime


def sunset(family: Family, now: dt.datetime) -> dt.time | None:
    """Heutiger Sonnenuntergang am Ort der Familie, sonst None."""
    if family.weather_latitude is None or family.weather_longitude is None:
        return None
    try:
        found = weather.forecast(
            family.weather_latitude, family.weather_longitude, family.timezone, now
        )
    except weather.WeatherUnavailable:
        return None
    return next((day.sunset for day in found.days if day.date == now.date()), None)


def _end(family: Family) -> dt.time:
    from app.api.frame import settings_of

    frame = settings_of(family)
    return dt.time.fromisoformat(frame.night_end) if frame.night_enabled else FALLBACK_END


def evening(family: Family, now: dt.datetime) -> Evening:
    """Ist gerade Abend? `now` in der Zeitzone der Familie."""
    tz = ZoneInfo(family.timezone)
    start = sunset(family, now) or FALLBACK_START
    end = _end(family)
    if end >= start:  # Ein Morgen nach dem Sonnenuntergang ergibt keinen Sinn.
        end = FALLBACK_END

    def at(day: dt.date, time: dt.time) -> dt.datetime:
        return dt.datetime.combine(day, time, tz)

    today = now.date()
    if now.time() < end:
        return Evening(active=True, until=at(today, end))
    if now.time() >= start:
        return Evening(active=True, until=at(today + dt.timedelta(days=1), end))
    return Evening(active=False, until=at(today, start))
