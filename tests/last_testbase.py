"""Laster testskjema og testdata inn i testbasen (database med navn som slutter på _test).

Kjøres automatisk før hver databasetest (se conftest.py), men kan også kjøres for hånd:
    BRIKKESYS_CFG=brikkesysweb_test.cfg python tests/last_testbase.py
ADVARSEL: tabellene races, classes, names, eventor_personid og invoicelevels i basen SLETTES og lages på nytt.
"""
import sys
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

ROT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROT))
import db  # noqa: E402

MAPPE = Path(__file__).resolve().parent


class IkkeTestbase(Exception):
    pass


def sjekk_testbase(cfg):
    if not cfg["database"].lower().endswith("_test"):
        raise IkkeTestbase(
            f"Nektet: databasen heter '{cfg['database']}'. Testene sletter og endrer data og kjøres bare mot en "
            f"database hvis navn slutter på _test. Sett BRIKKESYS_CFG til en testkonfigurasjon.")


def last():
    cfg = db.les_cfg()
    sjekk_testbase(cfg)
    c = pymysql.connect(**cfg, charset="utf8mb4", client_flag=CLIENT.MULTI_STATEMENTS, autocommit=True)
    try:
        with c.cursor() as cur:
            for fil in ("schema.sql", "data.sql"):
                cur.execute((MAPPE / fil).read_text(encoding="utf-8"))
                while cur.nextset():
                    pass
    finally:
        c.close()
    return cfg


if __name__ == "__main__":
    try:
        cfg = last()
    except IkkeTestbase as e:
        sys.exit(str(e))
    print(f"Testbasen {cfg['database']} på {cfg['host']}:{cfg['port']} er lastet på nytt.")
