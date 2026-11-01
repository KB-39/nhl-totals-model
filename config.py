# config.py
import os
from datetime import datetime, timezone

DATA_DIR = "data"
REPORTS_DIR = "reports"
DOCS_DIR = "docs"

# API Endpoints
NHL_SCHEDULE_URL = "https://api-web.nhle.com/v1/schedule/now"
DFO_URL = "https://www.dailyfaceoff.com/starting-goalies"

def get_utc_timestamp():
    return datetime.now(timezone.utc).isoformat()
