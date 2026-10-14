# Minimal crosswalk to normalize team names across NHL, Odds, DFO, and Historical MoneyPuck
TEAM_MAPPING = {
    "Anaheim Ducks": "ANA", "Ducks": "ANA",
    "Boston Bruins": "BOS", "Bruins": "BOS",
    "Buffalo Sabres": "BUF", "Sabres": "BUF",
    "Calgary Flames": "CGY", "Flames": "CGY",
    "Carolina Hurricanes": "CAR", "Hurricanes": "CAR",
    "Chicago Blackhawks": "CHI", "Blackhawks": "CHI",
    "Colorado Avalanche": "COL", "Avalanche": "COL",
    "Columbus Blue Jackets": "CBJ", "Blue Jackets": "CBJ",
    "Dallas Stars": "DAL", "Stars": "DAL",
    "Detroit Red Wings": "DET", "Red Wings": "DET",
    "Edmonton Oilers": "EDM", "Oilers": "EDM",
    "Florida Panthers": "FLA", "Panthers": "FLA",
    "Los Angeles Kings": "LAK", "Kings": "LAK", "L.A": "LAK",
    "Minnesota Wild": "MIN", "Wild": "MIN",
    "Montreal Canadiens": "MTL", "Canadiens": "MTL", "Montréal Canadiens": "MTL",
    "Nashville Predators": "NSH", "Predators": "NSH",
    "New Jersey Devils": "NJD", "Devils": "NJD", "N.J": "NJD",
    "New York Islanders": "NYI", "Islanders": "NYI",
    "New York Rangers": "NYR", "Rangers": "NYR",
    "Ottawa Senators": "OTT", "Senators": "OTT",
    "Philadelphia Flyers": "PHI", "Flyers": "PHI",
    "Pittsburgh Penguins": "PIT", "Penguins": "PIT",
    "San Jose Sharks": "SJS", "Sharks": "SJS", "S.J": "SJS",
    "Seattle Kraken": "SEA", "Kraken": "SEA",
    "St. Louis Blues": "STL", "St Louis Blues": "STL", "Blues": "STL",
    "Tampa Bay Lightning": "TBL", "Lightning": "TBL", "T.B": "TBL",
    "Toronto Maple Leafs": "TOR", "Maple Leafs": "TOR",
    "Utah Hockey Club": "UTA", "Utah": "UTA", "Utah HC": "UTA", "Utah Mammoth": "UTA", "Mammoth": "UTA", "ARI": "UTA", "PHX": "UTA",
    "Vancouver Canucks": "VAN", "Canucks": "VAN",
    "Vegas Golden Knights": "VGK", "Golden Knights": "VGK",
    "Washington Capitals": "WSH", "Capitals": "WSH",
    "Winnipeg Jets": "WPG", "Jets": "WPG", "ATL": "WPG"
}

def normalize_team(name):
    return TEAM_MAPPING.get(str(name).strip(), str(name).strip())
