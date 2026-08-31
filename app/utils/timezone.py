# app/utils/timezone.py
# ===================================================
# 🕐 CuriousPaths - Timezone Utilities
# ===================================================

from datetime import datetime, timezone
import pytz


def to_swedish_time(dt):
    """
    Konvertera UTC-tid till svensk tid (Europe/Stockholm).
    Hanterar automatiskt sommartid/vintertid.
    """
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    swedish_tz = pytz.timezone('Europe/Stockholm')
    return dt.astimezone(swedish_tz)


def from_swedish_time(dt):
    """
    Konvertera en naiv datetime (svensk lokal tid, t.ex. från ett formulär)
    till en tidszon-medveten UTC-tid. Hanterar automatiskt sommartid/vintertid.

    Args:
        dt: naiv datetime-objekt i svensk lokal tid

    Returns:
        datetime i UTC, timezone-aware (eller None om dt är None)
    """
    if not dt:
        return None

    swedish_tz = pytz.timezone('Europe/Stockholm')

    if dt.tzinfo is not None:
        # Redan tidszon-medveten – konvertera bara till UTC
        return dt.astimezone(timezone.utc)

    # Lokalisera den naiva tiden som svensk tid, konvertera sedan till UTC
    localized = swedish_tz.localize(dt)
    return localized.astimezone(timezone.utc)


def swedish_datetime_str(dt, format='%Y-%m-%d %H:%M'):
    """
    Formatera datetime till svensk tid som sträng.
    
    Args:
        dt: datetime-objekt (UTC)
        format: strftime-format
    
    Returns:
        Formaterad sträng i svensk tid
    """
    swedish_dt = to_swedish_time(dt)
    if not swedish_dt:
        return ""
    
    return swedish_dt.strftime(format)