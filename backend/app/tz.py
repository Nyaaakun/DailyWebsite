from datetime import date, datetime, timedelta, timezone

# Fixed UTC+8: Taiwan has no DST, and Windows lacks tzdata for ZoneInfo.
TAIPEI = timezone(timedelta(hours=8))


def today_tw() -> date:
    return datetime.now(TAIPEI).date()
