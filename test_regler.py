import pytest
from regler import *

def rad(status, **kw):
    r = dict(name="Ola", club="OK", classid=1, ecardno=100, status=status); r.update(kw); return r

def test_alle_14_statuser_dekket():
    assert LAAST | AVMELDT | APEN == set("ACDEINXSRHWVQP")
    assert not (LAAST & APEN) and not (AVMELDT & APEN) and not (LAAST & AVMELDT)

def test_navn_alltid():
    for s in "ACDEINXSRHWVQP":
        g = rad(s); assert valider(g, {"name": "Ola N"}) == []

@pytest.mark.parametrize("s", list("RADQC") + ["V"])
def test_laast_gruppe_avviser_klasse_brikke_status(s):
    g = rad(s)
    for f, v in [("classid", 2), ("ecardno", 5), ("status", "I")]:
        assert valider(g, {f: v}), (s, f)

@pytest.mark.parametrize("s", list("EINXSHWP"))
def test_apen_gruppe(s):
    g = rad(s)
    assert valider(g, {"classid": 2, "ecardno": 5}) == []
    assert valider(g, {"status": "N"}) == []
    assert valider(g, {"status": "A"})   # resultatstatus
    assert valider(g, {"status": "V"})   # avmelding fra weben ikke tillatt

def test_uendret_feltsendring_ignoreres():
    assert bygg_update(7, rad("I"), {"name": "Ola", "club": "OK"}) is None

def test_ukjent_felt():
    with pytest.raises(ValueError): bygg_update(7, rad("I"), {"startnr": 3})

def test_sql_navn_uten_statusvakt():
    sql, p = bygg_update(7, rad("A"), {"name": "Ola N"})
    assert sql == "UPDATE names SET `name` = %s WHERE id = %s AND `name` <=> %s"
    assert p == ["Ola N", 7, "Ola"]

def test_sql_brikke_med_statusvakt():
    sql, p = bygg_update(7, rad("H"), {"ecardno": 5})
    assert sql == "UPDATE names SET `ecardno` = %s WHERE id = %s AND `ecardno` <=> %s AND status = %s"
    assert p == [5, 7, 100, "H"]

def test_sql_statusendring_uten_ekstra_vakt():
    sql, p = bygg_update(7, rad("I"), {"status": "N", "ecardno": None})
    assert sql.count("`status` <=> %s") == 1          # gammel status sjekkes én gang
    assert not sql.endswith("AND status = %s")        # ingen dobbel vakt
    assert p == ["N", None, 7, "I", 100]

class Cur:
    def __init__(s, n): s.n = n
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def execute(s, sql, p): s.sql, s.p = sql, p
    @property
    def rowcount(s): return s.n
class Conn:
    def __init__(s, n): s.c = Cur(n); s.committed = False
    def cursor(s): return s.c
    def commit(s): s.committed = True

def test_oppdater_ok_og_konflikt():
    assert oppdater_deltaker(Conn(1), 7, rad("I"), {"ecardno": 5}) is True
    assert oppdater_deltaker(Conn(0), 7, rad("I"), {"ecardno": 5}) is False

import datetime
def test_starttid_apen_og_laast():
    g = rad("I", starttime=datetime.datetime(2026, 6, 11, 18, 0))
    ny = datetime.datetime(2026, 6, 11, 18, 5)
    assert valider(g, {"starttime": ny}) == []
    sql, p = bygg_update(7, g, {"starttime": ny})
    assert sql.endswith("AND status = %s") and p == [ny, 7, g["starttime"], "I"]
    g2 = rad("A", starttime=datetime.datetime(2026, 6, 11, 18, 0))
    assert valider(g2, {"starttime": ny})

def test_klasse_laast_naar_courceid_satt():
    g = rad("I", courceid=5)
    assert valider(g, {"classid": 2})
    assert valider(g, {"ecardno": 9}) == []          # brikke kan fortsatt endres
    assert valider(rad("I", courceid=None), {"classid": 2}) == []

def test_klassebytte_har_courceid_vakt():
    sql, p = bygg_update(7, rad("I", courceid=None), {"classid": 2})
    assert sql.endswith("AND status = %s AND courceid IS NULL")
    assert p == [2, 7, 1, "I"]
