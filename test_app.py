"""Flyttest mot testbase. Krever BRIKKESYS_CFG som peker på en TESTBASE (aldri live)."""
import re, pytest, db
import app as appmod

@pytest.fixture
def k(testbase):
    appmod.app.config["TESTING"] = True
    c = appmod.app.test_client()
    c.get("/lop")
    return c

def csrf(c, side="/lop"):
    with c.session_transaction() as s:
        return s["csrf"]

def velg(c, rid):
    return c.post("/lop", data={"csrf": csrf(c), "raceid": rid})

def skjema_gamle(html):
    return re.search(r'name="gamle" value="([^"]+)"', html).group(1)

def post(c, nid, **kw):
    r = c.get(f"/deltaker/{nid}")
    d = {"csrf": csrf(c), "gamle": skjema_gamle(r.get_data(as_text=True))}
    d.update(kw)
    return c.post(f"/deltaker/{nid}", data=d)

def rad(nid):
    with appmod.app.app_context():
        return db.hent_en("SELECT * FROM names WHERE id=%s", (nid,))

def test_liste_og_sok(k):
    velg(k, 214)
    h = k.get("/deltakere").get_data(as_text=True)
    assert "Rediger" in h
    h = k.get("/deltakere?q=540532", headers={"HX-Request": "true"}).get_data(as_text=True)
    assert h.count("Rediger") == 2 and "<html" not in h
    assert "Ingen treff" in k.get("/deltakere?q=zzzz", headers={"HX-Request": "true"}).get_data(as_text=True)
    assert "Ingen treff" in k.get("/deltakere?q=%25", headers={"HX-Request": "true"}).get_data(as_text=True)

def test_csrf_krav(k):
    assert k.post("/lop", data={"raceid": 214}).status_code == 400

def test_endre_navn_aeoeaa(k):
    velg(k, 214)
    r = post(k, 17159, name="Åse Ødegård", club="Ås IL")
    assert r.status_code == 302
    assert rad(17159)["name"] == "Åse Ødegård"

def test_last_status_kan_ikke_endre_klasse(k):
    velg(k, 214)
    # finn en rad med status A
    with appmod.app.app_context():
        a = db.hent_en("SELECT id, classid FROM names WHERE raceid=214 AND status='A' LIMIT 1")
    r = post(k, a["id"], name="X Navn", club="K", classid="3", status="I")
    assert rad(a["id"])["classid"] == a["classid"]
    assert rad(a["id"])["status"] == "A"

def test_stafett_klasse_last(k):
    velg(k, 214)
    h = k.get("/deltaker/18000").get_data(as_text=True)
    assert "disabled" in h
    before = rad(18000)["classid"]
    post(k, 18000, name=rad(18000)["name"], club="", classid="3", ecardno="", starttid="", status="I")
    assert rad(18000)["classid"] == before

def test_konflikt_samtidig_endring(k):
    velg(k, 214)
    r = k.get("/deltaker/17159")
    gamle = skjema_gamle(r.get_data(as_text=True))
    with appmod.app.app_context():       # noen andre (Brikkesys) endrer navnet
        c = db.conn(); c.cursor().execute("UPDATE names SET name='Annen Endring' WHERE id=17159"); c.commit()
    r = k.post("/deltaker/17159", data={"csrf": csrf(k), "gamle": gamle, "name": "Min Endring", "club": ""})
    assert r.status_code == 409
    assert rad(17159)["name"] == "Annen Endring"

def test_brikkekonflikt_advarsel(k):
    velg(k, 214)
    with appmod.app.app_context():
        r_ = db.hent_en("SELECT * FROM names WHERE id=17163")
    # sett 17165 sin brikke til noe annet først, så tilbake til 540532 via skjema
    r = post(k, 17165, name=rad(17165)["name"], club=rad(17165)["club"] or "", classid=str(rad(17165)["classid"] or ""),
             ecardno="111111", starttid="", status="I")
    assert rad(17165)["ecardno"] == 111111
    r = post(k, 17165, name=rad(17165)["name"], club=rad(17165)["club"] or "", classid=str(rad(17165)["classid"] or ""),
             ecardno="540532", starttid="", status="I")
    assert r.status_code == 200 and "allerede brukt" in r.get_data(as_text=True)
    assert rad(17165)["ecardno"] == 111111
    r = post(k, 17165, name=rad(17165)["name"], club=rad(17165)["club"] or "", classid=str(rad(17165)["classid"] or ""),
             ecardno="540532", starttid="", status="I", bruk_likevel="1")
    assert r.status_code == 302 and rad(17165)["ecardno"] == 540532

def test_starttid(k):
    velg(k, 214)
    r = post(k, 17165, name=rad(17165)["name"], club=rad(17165)["club"] or "", classid=str(rad(17165)["classid"] or ""),
             ecardno=str(rad(17165)["ecardno"] or ""), starttid="11:30:15", status="I")
    assert r.status_code == 302 and rad(17165)["starttime"].strftime("%H:%M:%S") == "11:30:15"

def test_brikke_delsok(k):
    velg(k, 214)
    h = k.get("/deltakere?q=4053", headers={"HX-Request": "true"}).get_data(as_text=True)
    assert h.count("Rediger") == 2          # 540532 x2, delsøk
    h = k.get("/deltakere?q=1", headers={"HX-Request": "true"}).get_data(as_text=True)
    assert "Rediger" in h

def test_startnr_soeker_ikke(k):
    velg(k, 214)
    with appmod.app.app_context():
        r = db.hent_en("SELECT startnr FROM names WHERE raceid=214 AND startnr IS NOT NULL AND startnr NOT IN (SELECT ecardno FROM names WHERE ecardno IS NOT NULL) LIMIT 1")
    if r:
        h = k.get(f"/deltakere?q={r['startnr']}", headers={"HX-Request": "true"}).get_data(as_text=True)
        assert "Ingen treff" in h

def test_flersortering(k):
    velg(k, 214)
    h = k.get("/deltakere?sort=klubb,-navn").get_data(as_text=True)
    assert "<sup>1</sup>" in h and "<sup>2</sup>" in h
    assert k.get("/deltakere?sort=evil;drop,-navn,navn").status_code == 200
    assert appmod.tolk_sort("klubb,-navn,klubb,x") == [("klubb", "opp"), ("navn", "ned")]
    assert appmod.tolk_sort("") == [("navn", "opp")]

def test_sortering_huskes_etter_lagring(k):
    velg(k, 214)
    k.get("/deltakere?q=&sort=klubb,-navn")
    r = post(k, 17165, name=rad(17165)["name"], club=rad(17165)["club"] or "", classid=str(rad(17165)["classid"] or ""),
             ecardno=str(rad(17165)["ecardno"] or ""), starttid="", status="I")
    assert r.status_code == 302
    h = k.get("/deltakere").get_data(as_text=True)
    assert 'value="klubb,-navn"' in h

def test_eventor_navn_last(k):
    velg(k, 214)
    h = k.get("/deltaker/17160").get_data(as_text=True)
    assert "readonly" in h
    navn = rad(17160)["name"]
    post(k, 17160, name="Hacker Navn", club="Andebu IL")
    assert rad(17160)["name"] == navn
    post(k, 17160, name=navn, club="Andebu IL X")
    assert rad(17160)["club"] == "Andebu IL X"
    post(k, 17160, name=navn, club="Andebu IL")

def test_forslag(k):
    assert k.get("/forslag?felt=club&q=Notod").get_json()["forslag"] == "Notodden OL"
    assert k.get("/forslag?felt=club&q=N").get_json()["forslag"] == ""
    assert k.get("/forslag?felt=name&q=%25%25").get_json()["forslag"] == ""
    assert k.get("/forslag?felt=passord&q=ab").get_json()["forslag"] == ""

def _felt(nid):
    r = rad(nid)
    return dict(name=r["name"], club=r["club"] or "", classid=str(r["classid"] or ""), ecardno=str(r["ecardno"] or ""), starttid="", status=r["status"])

def test_pris_vises_og_lastes_av(k):
    velg(k, 214)
    h = k.get("/deltaker/17162").get_data(as_text=True)
    assert "Leiebrikke" in h and "pris_dialog" in h and "P 17-" in h

def test_pris_uten_aktivt_valg_endres_ikke(k):
    velg(k, 214)
    before = rad(17162)["invoicelevel"]
    post(k, 17162, **_felt(17162), pris=["16"])        # uten pris_aktiv
    assert rad(17162)["invoicelevel"] == before

def test_pris_endring_bevarer_skjulte_bits(k):
    velg(k, 214)
    assert rad(17162)["invoicelevel"] == 129          # 1 + skjult bit 128
    r = post(k, 17162, **_felt(17162), pris_aktiv="1", pris=["1", "16"])   # legg til leiebrikke
    assert r.status_code == 302 and rad(17162)["invoicelevel"] == 129 + 16
    post(k, 17162, **_felt(17162), pris_aktiv="1", pris=["2", "999"])      # ukjent bit ignoreres
    assert rad(17162)["invoicelevel"] == 128 + 2
    post(k, 17162, **_felt(17162), pris_aktiv="1", pris=["1"])
    assert rad(17162)["invoicelevel"] == 129

def test_pris_kan_endres_uavhengig_av_status(k):
    velg(k, 214)
    with appmod.app.app_context():
        a = db.hent_en("SELECT id, invoicelevel FROM names WHERE raceid=214 AND status='A' LIMIT 1")
    r = post(k, a["id"], name=rad(a["id"])["name"], club=rad(a["id"])["club"] or "", pris_aktiv="1", pris=["16", "1"])
    assert r.status_code == 302
    assert rad(a["id"])["invoicelevel"] == 17 | (a["invoicelevel"] & ~127)
    assert rad(a["id"])["status"] == "A"
    post(k, a["id"], name=rad(a["id"])["name"], club=rad(a["id"])["club"] or "", pris_aktiv="1", pris=[str(a["invoicelevel"] & 127)] if a["invoicelevel"] & 127 else [])
    assert rad(a["id"])["invoicelevel"] == a["invoicelevel"]

def test_pris_samtidig_endring(k):
    velg(k, 214)
    gamle = skjema_gamle(k.get("/deltaker/17162").get_data(as_text=True))
    with appmod.app.app_context():
        c = db.conn(); c.cursor().execute("UPDATE names SET invoicelevel=invoicelevel|2 WHERE id=17162"); c.commit()
    r = k.post("/deltaker/17162", data={"csrf": csrf(k), "gamle": gamle, "name": rad(17162)["name"], "club": "", "pris_aktiv": "1", "pris": ["1", "16"], "status": "I", "starttid": "", "ecardno": ""})
    assert r.status_code == 409
    with appmod.app.app_context():
        c = db.conn(); c.cursor().execute("UPDATE names SET invoicelevel=129 WHERE id=17162"); c.commit()

def test_liste_viser_priskoder_og_sist_endret(k):
    velg(k, 214)
    h = k.get("/deltakere?q=Sveinung").get_data(as_text=True)
    assert "P 17-" in h
    post(k, 17162, name=rad(17162)["name"], club=rad(17162)["club"] or "", classid=str(rad(17162)["classid"] or ""), ecardno=str(rad(17162)["ecardno"] or ""), starttid="", status="I")
    h = k.get("/deltakere").get_data(as_text=True)
    assert 'id="r17162" class="table-success"' in h
    assert 'class="table-success"' not in k.get("/deltakere").get_data(as_text=True)


def ny_felt(**kw):
    d = dict(name="Test Nysen", club="Ny IL", classid="1", ecardno="", starttid="", pris_aktiv="0")
    d.update(kw); return d

def ny_post(k, **kw):
    h = k.get("/ny").get_data(as_text=True)
    nonce = re.search(r'name="nonce" value="([^"]+)"', h).group(1)
    return k.post("/ny", data=dict(ny_felt(**kw), csrf=csrf(k), nonce=nonce)), nonce

def slett_ny(navn="Test Nysen"):
    with appmod.app.app_context():
        c = db.conn(); c.cursor().execute("DELETE FROM names WHERE name=%s", (navn,)); c.commit()

def sist_ny(navn="Test Nysen"):
    with appmod.app.app_context():
        return db.hent_en("SELECT * FROM names WHERE name=%s ORDER BY id DESC LIMIT 1", (navn,))

def test_tellere(k):
    velg(k, 214)
    h = k.get("/deltakere").get_data(as_text=True)
    with appmod.app.app_context():
        alle = db.hent("SELECT status, COUNT(*) n FROM names WHERE raceid=214 GROUP BY status")
    per = {x["status"]: x["n"] for x in alle}
    loper = sum(n for s, n in per.items() if s not in "NXV")
    mal = sum(n for s, n in per.items() if s in "ADERQP")
    assert f"Løpere <strong>{loper}</strong>" in h and f"Ute <strong>{loper - mal}</strong>" in h

def test_ny_paamelding_priser_og_timecalculation(k):
    velg(k, 214)
    try:
        r, _ = ny_post(k)
        assert r.status_code == 302
        n = sist_ny()
        assert n["status"] == "I" and n["raceid"] == 214 and n["classid"] == 1
        with appmod.app.app_context():
            kl = db.hent_en("SELECT invoicelevel, timecalculation FROM classes WHERE id=1")
            lop_ = db.hent_en("SELECT timecalculation FROM races WHERE id=214")
        assert n["invoicelevel"] == 33 == kl["invoicelevel"]
        assert n["timecalculation"] == "3"
    finally:
        slett_ny()

def test_ny_timecalculation_fra_race_naar_klasse_null(k):
    velg(k, 214)
    with appmod.app.app_context():
        c = db.conn(); cur = c.cursor()
        cur.execute("UPDATE classes SET timecalculation=NULL WHERE id=2"); cur.execute("UPDATE races SET timecalculation='7' WHERE id=214"); c.commit()
    try:
        ny_post(k, classid="2")
        assert sist_ny()["timecalculation"] == "7" and sist_ny()["invoicelevel"] == 5
    finally:
        slett_ny()

def test_ny_pris_overstyrt_og_status_laast(k):
    velg(k, 214)
    try:
        h = k.get("/ny").get_data(as_text=True)
        assert 'name="status" disabled' in h and "Ny påmelding" in h
        ny_post(k, pris_aktiv="1", pris=["16", "2"], status="A")      # status fra skjema ignoreres
        n = sist_ny()
        assert n["status"] == "I" and (n["invoicelevel"] & 127) == 18
    finally:
        slett_ny()

def test_ny_valideringer_og_dobbel_innsending(k):
    velg(k, 214)
    r, _ = ny_post(k, name=" ")
    assert r.status_code == 422
    r, _ = ny_post(k, classid="")
    assert r.status_code == 422
    r, nonce = ny_post(k)
    try:
        assert r.status_code == 302
        k.post("/ny", data=dict(ny_felt(), csrf=csrf(k), nonce=nonce))      # dobbel innsending
        with appmod.app.app_context():
            assert db.hent_en("SELECT COUNT(*) n FROM names WHERE name='Test Nysen'")["n"] == 1
    finally:
        slett_ny()

def test_ny_advarsel_dublett_og_brikke(k):
    velg(k, 214)
    try:
        ny_post(k)
        r, _ = ny_post(k)                                   # samme navn igjen
        assert r.status_code == 200 and "samme navn" in r.get_data(as_text=True)
        r, _ = ny_post(k, name="Test Nysen2", ecardno="540532")
        assert "allerede brukt" in r.get_data(as_text=True) and sist_ny("Test Nysen2") is None
        r, _ = ny_post(k, name="Test Nysen2", ecardno="540532", bruk_likevel="1")
        assert r.status_code == 302 and sist_ny("Test Nysen2")["ecardno"] == 540532
    finally:
        slett_ny(); slett_ny("Test Nysen2")


def _sett_inn(navn, klubb, raceid, ecard):
    with appmod.app.app_context():
        c = db.conn(); c.cursor().execute("INSERT INTO names (name,club,classid,status,raceid,ecardno) VALUES (%s,%s,NULL,'A',%s,%s)", (navn, klubb, raceid, ecard)); c.commit()

def test_brikkehistorikk(k):
    velg(k, 214)
    try:
        _sett_inn("Hist Person", "Gamle IL", 213, 123456)     # eldre løp, 6 siffer
        _sett_inn("Hist Person", "Mellom IL", 213, 7654321)   # 7 siffer: ikke løpets type
        _sett_inn("Hist Person", "Nyere IL", 214, 654321)     # nyere løp, 6 siffer
        d = k.get("/brikkehistorikk?name=Hist Person").get_json()
        assert d["siffer"] == 6
        assert [b["brikke"] for b in d["brikker"]] == [654321, 123456]
        assert d["brikker"][0]["klubb"] == "Nyere IL" and d["brikker"][0]["dato"] == "11.06.2026"
        assert k.get("/brikkehistorikk?name=Finnes Ikke").get_json()["brikker"] == []
        assert k.get("/brikkehistorikk?name=").get_json()["brikker"] == []
        assert 'id="brikke_eldre"' in k.get("/ny").get_data(as_text=True)
        assert 'id="brikke_eldre"' not in k.get("/deltaker/17162").get_data(as_text=True)
    finally:
        with appmod.app.app_context():
            c = db.conn(); c.cursor().execute("DELETE FROM names WHERE name='Hist Person'"); c.commit()
