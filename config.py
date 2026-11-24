# config.py
import os
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    CT_TZ = ZoneInfo("America/Chicago")
except Exception:
    CT_TZ = timezone(timedelta(hours=-6))

DATA_DIR = "data"
REPORTS_DIR = "reports"
DOCS_DIR = "docs"

# API Endpoints
NHL_SCHEDULE_URL = "https://api-web.nhle.com/v1/schedule/now"
DFO_URL = "https://www.dailyfaceoff.com/starting-goalies"


def get_utc_timestamp():
    return datetime.now(timezone.utc).isoformat()


def get_nhl_date(now=None):
    """
    Active NHL slate date (YYYY-MM-DD) in US Central Time.
    Rolls over at 5:00 AM CT so late West Coast games stay on the active
    slate past midnight CT while morning pipelines advance to today's slate.
    """
    dt = now or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    ct_dt = dt.astimezone(CT_TZ)
    return (ct_dt - timedelta(hours=5)).strftime("%Y-%m-%d")


def format_ct_timestamp(now=None):
    dt = now or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    ct = dt.astimezone(CT_TZ)
    hour = ct.strftime("%I").lstrip("0") or "12"
    return f"{ct.strftime('%b %d')}, {hour}:{ct.strftime('%M %p')} CT"
