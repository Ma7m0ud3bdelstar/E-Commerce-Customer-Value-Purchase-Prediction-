import re
from pathlib import Path

import duckdb
import pandas as pd

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)

OUT = Path("data/processed/analytics")
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect("data/ecommerce.duckdb")
text = Path("sql/analytics.sql").read_text(encoding="utf-8")

# the file is split into blocks, each one starts with "-- name: <query_name>"
blocks = re.split(r"(?m)^-- name:\s*", text)[1:]
for block in blocks:
    name, _, sql = block.partition("\n")
    name = name.strip()
    m = re.search(r"(?m)^-- show:\s*(\d+)\s*$", sql)
    show = int(m.group(1)) if m else 15

    cur = con.execute(sql)
    if name.startswith("00_"):
        print(f"ran {name}")
        continue

    df = cur.df()
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"\n=== {name} ({len(df):,} rows) ===")
    print(df.head(show).to_string(index=False))

con.close()