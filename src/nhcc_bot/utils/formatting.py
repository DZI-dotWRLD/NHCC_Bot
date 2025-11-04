import datetime as dt


def human_dt_from_iso(value: str) -> str:
    try:
        d = dt.datetime.fromisoformat(value)
        return d.strftime("%b %d, %Y %I:%M %p")
    except Exception:
        return value


def human_date_from_iso(value: str) -> str:
    try:
        d = dt.date.fromisoformat(value)
        return d.strftime("%b %d, %Y")
    except Exception:
        return value

