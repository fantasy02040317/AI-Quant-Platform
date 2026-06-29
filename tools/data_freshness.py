from datetime import datetime, timezone

def data_age_days(latest_timestamp):
    if latest_timestamp is None:
        return 999999
    ts = latest_timestamp
    if getattr(ts, "tzinfo", None) is None:
        ts = ts.tz_localize("UTC")
    now = datetime.now(timezone.utc)
    return (now.date() - ts.date()).days

def is_data_fresh(latest_timestamp, max_days=3):
    return data_age_days(latest_timestamp) <= max_days
