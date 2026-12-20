"""Databasetilgang for weben. Ren SQL via pymysql, ingen ORM. En tilkobling per request."""
import configparser
import os
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT
from flask import g

CFG = Path(os.environ.get("BRIKKESYS_CFG", Path(__file__).resolve().parent / "brikkesysweb.cfg"))


def les_cfg():
    cp = configparser.ConfigParser()
    if not cp.read(CFG, encoding="utf-8-sig"):
        raise RuntimeError(f"Fant ikke konfigurasjonsfil: {CFG} (sett BRIKKESYS_CFG)")
    m = cp["mysql"]
    return dict(host=m.get("host", "localhost"), port=m.getint("port", 3306),
                user=m.get("user", "root"), password=m.get("password", ""),
                database=m.get("database", "resultatdatabase"))


def conn():
    if "db" not in g:
        c = les_cfg()
        g.db = pymysql.connect(**c, charset="utf8mb4", client_flag=CLIENT.FOUND_ROWS,
                               cursorclass=pymysql.cursors.DictCursor, autocommit=False)
    return g.db


def lukk(_exc=None):
    c = g.pop("db", None)
    if c is not None:
        c.close()


def hent(sql, params=()):
    with conn().cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    conn().commit()
    return rows


def hent_en(sql, params=()):
    r = hent(sql, params)
    return r[0] if r else None
