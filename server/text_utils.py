from datetime import date, timedelta



import re
from pathlib import Path
from string import capwords

DATA_DIR = Path(__file__).parent / "data"

def load_kv(filename):
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        text = dict(line.strip().split("=", 1) for line in f if "=" in line)
        return text

ABBREV = load_kv("abbreviations.txt")
SHELF_LIFE = {k.lower(): int(v) for k, v in load_kv("shelf_life.txt").items()}


def clean_title(title: str):
    if not title:
        return None
    title = re.sub(r"\s*#\d+", "", title)
    title = " ".join(ABBREV.get(w.upper(), w) for w in title.split())
    return title

def clean_description(description: str):
    clean_str = re.sub(r"^(?:E\s*\d+|\d{4,})\s*", "", description)
    clean_str = re.sub(r"\.\d{2}\s*[A-Z]?$", "", clean_str)
    desc = clean_str.split()
    desc = " ".join(ABBREV.get(w.upper(), w) for w in desc)
    desc = capwords(desc)
    return desc or description

def calc_shelf_life(purchase_date: date, description: str):
    words = description.lower().split()
    for key in SHELF_LIFE:
        if key in words:
            return purchase_date + timedelta(days=SHELF_LIFE[key])
        else:
            print()




# TESTING 
if __name__ == "__main__":
    print(calc_shelf_life(date(2026, 12, 10), "Spinach"))
    print(calc_shelf_life(date(2026, 12, 10), "Dragon Fruit"))
    print(calc_shelf_life(date(2026, 12, 10), "Kirkland Organic Spinach"))
    # print(clean_description("E4860002 KS BF HAM EGGS"))
