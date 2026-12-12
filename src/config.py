"""Project Settings: Folders and Leagues Downloaded From Cricsheet"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
ZIP_DIR = RAW_DIR / "_zips"
PROCESSED_DIR = DATA_DIR / "processed"

BASE_URL = "https://cricsheet.org/downloads/{code}_male_json.zip"

# Code: (Full Name, Country / Region)
# Men's T20 leagues only
# The Hundred is excluded, although it counts towards official T20 statistics.
# Its rules (100 balls per innings, with 5 balls per set and bowlers being able to bowl 2 sets in a row) do not fit a 20-over simulator.

LEAGUES = {
    "ipl": ("Indian Premier League", "India"),
    "sma": ("Syed Mushtaq Ali Trophy", "India"),
    "bbl": ("Big Bash League", "Australia"),
    "psl": ("Pakistan Super League", "Pakistan"),
    "cpl": ("Caribbean Premier League", "West Indies"),
    "sat": ("SA20", "South Africa"),
    "ilt": ("International League T20", "UAE"),
    "mlc": ("Major League Cricket", "USA"),
    "ntb": ("T20 Blast", "England"),
    "ssm": ("Super Smash", "New Zealand"),
    "bpl": ("Bangladesh Premier League", "Bangladesh"),
    "lpl": ("Lanka Premier League", "Sri Lanka"),
    "t20s": ("T20 Internationals", "International"),
}


def url_for(code: str) -> str:
    return BASE_URL.format(code=code)