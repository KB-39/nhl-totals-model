import os
from datetime import datetime, timezone

ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")

DATA_DIR = "data"
REPORTS_DIR = "reports"
DOCS_DIR = "docs"

# API Endpoints
NHL_SCHEDULE_URL = "https://api-web.nhle.com/v1/schedule/now"
ODDS_API_URL = "https://api.the-odds-api.com/v4/sports/icehockey_nhl/odds/"
DFO_URL = "https://www.dailyfaceoff.com/starting-goalies"

def get_utc_timestamp():
    return datetime.now(timezone.utc).isoformat()
