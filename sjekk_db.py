"""Sjekker at konfigurasjonsfilen og databasen virker. Brukes av installasjonsskriptene.
Bruk:  python sjekk_db.py     (leser brikkesysweb.cfg eller BRIKKESYS_CFG)
Avslutter med kode 0 hvis OK, ellers 1.
"""
import sys

import pymysql

import db

try:
    c = db.les_cfg()
    kobling = pymysql.connect(**c, connect_timeout=5, charset="utf8mb4")
    with kobling.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM races")
        n = cur.fetchone()[0]
    kobling.close()
except Exception as e:                                  # noqa: BLE001 - vi vil bare vise årsaken
    print(f"Ingen kontakt med databasen: {e}")
    sys.exit(1)
print(f"Databasen virker ({c['database']} på {c['host']}:{c['port']}, {n} løp).")
