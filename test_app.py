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
    assert f"Forventet <strong>{loper}</strong>" in h and f"Mangler <strong>{loper - mal}</strong>" in h
    assert f"Underveis <strong>{per.get('H', 0)}</strong>" in h
    assert h.index("I mål <strong>") < h.index("Underveis <strong>") < h.index("Mangler <strong>")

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


def test_resultater_oversikt(k):
    velg(k, 214)
    h = k.get("/resultater").get_data(as_text=True)
    assert "Alle i mål" in h                                   # klasse N er ferdig
    assert h.index("Forventet") < h.index("I mål") < h.index("Underveis") < h.index("Mangler")
    for tekst in ("Velg alle", "Velg ingen", "Velg ferdige", ">Vis<"):
        assert tekst in h
    assert 'target="_blank"' in h and 'action="/resultater/vis"' in h
    assert "Hugo A. Christensen" not in h                      # selve resultatene ligger på /resultater/vis
    assert "Ny side per klasse" not in h and "verktoylinje" in h
    assert 'data-ferdig="1"' in h and 'data-ferdig="0"' in h

def test_resultater_vis_rangering(k):
    velg(k, 214)
    h = k.get("/resultater/vis?klasse=4").get_data(as_text=True)
    assert "Ida Ås" in h and "Per Berg" in h and "Hugo A. Christensen" not in h
    rader = re.findall(r"<td>(\d*)</td><td>(Ida Ås|Ola Moe|Per Berg)</td>", h)
    assert dict((n, p) for p, n in rader) == {"Ida Ås": "1", "Ola Moe": "1", "Per Berg": "3"}
    assert "35:10" in h and "+5:10" in h
    assert "Sander Endresen" not in h                          # V vises ikke
    assert "window.print()" in h and "verktoylinje" in h and "Ny side per klasse" in h
    assert "<th>Start</th>" not in h and "<th>Status</th>" not in h       # ingen start- og statuskolonne
    assert "Per Berg" in h and 'class="text-end ikke-ok">DSQ</td>' in h    # Eva Lund (D): kode i tidskolonnen
    assert "portrait" in h

def test_resultater_vis_valg_topp_og_stafett(k):
    velg(k, 214)
    h = k.get("/resultater/vis?klasse=1&klasse=4").get_data(as_text=True)
    assert "Hugo A. Christensen" in h and "Ida Ås" in h and "Martin Aske" not in h
    assert "Ingen klasser valgt" in k.get("/resultater/vis").get_data(as_text=True)
    h = k.get("/resultater/vis?klasse=4&topp=1").get_data(as_text=True)
    assert "Ida Ås" in h and "Ola Moe" in h and "Per Berg" not in h
    assert 'id="nyside" checked' in k.get("/resultater/vis?klasse=4&nyside=1").get_data(as_text=True)
    assert 'id="nyside" checked' not in k.get("/resultater/vis?klasse=4").get_data(as_text=True)
    velg(k, 213)
    h = k.get("/resultater/vis?klasse=12&klasse=11").get_data(as_text=True)
    assert "lagresultat vises ikke" in h and "Annen Løper" in h


def test_modusbryter_og_knapp_i_listen(k):
    velg(k, 214)
    h = k.get("/deltakere").get_data(as_text=True)
    assert "Rediger</a>" in h and "/deltaker/17159" in h and "Stemplinger</a>" in h
    h = k.get("/deltakere?modus=stemplinger").get_data(as_text=True)
    assert "/stemplinger/17159" in h and "/deltaker/17159" not in h
    h = k.get("/deltakere?q=Hugo", headers={"HX-Request": "true"}).get_data(as_text=True)   # modus huskes i søk
    assert "/stemplinger/" in h
    h = k.get("/deltakere?modus=rediger").get_data(as_text=True)
    assert "/deltaker/17159" in h and "/stemplinger/17159" not in h

def test_stemplinger_eksempel_fra_pdf(k):
    velg(k, 214)
    h = k.get("/stemplinger/17159").get_data(as_text=True)
    for t in ("7:04", "8:58", "9:12", "10:15", "16:12", "17:14", "22:03"):
        assert t in h
    assert "Mangler 4. post" in h and "Mangler 6. post" in h and h.count("Post som ikke tilhører løypa") == 2
    assert "MÅL" in h and "40:58" in h and "161" in h                    # målposten = siste kode i løypa
    assert "Brikken ble lest av" not in h and "41:40" not in h and "Mangler MÅL" not in h
    assert "250</td>" not in h                                             # avlesingen er ikke en rad
    assert "Mangler 2 poster" in h and "2 stemplinger utenfor løypa" in h
    assert "Tidene er brikketid (tid fra nulling)." in h                # B: ingen justering

def test_stemplinger_justert_for_starttid_og_loype_via_classcource(k):
    velg(k, 214)
    h = k.get("/stemplinger/17160").get_data(as_text=True)               # case 2: klasse -> løype
    assert "Løype <strong>Løype 1</strong>" in h
    assert "5:10" in h and "5:30" in h and "7:20" in h and "9:40" in h    # 430,450,560,700 minus 120
    assert "MÅL" in h and "Brikken ble lest av" not in h and "251</td>" not in h
    assert "Tider fra starttid." in h and "justert med" not in h and "Ingen poster mangler" in h and "1 stempling utenfor løypa" in h

def test_stemplinger_loype_paa_loper_og_manglende_nulltid(k):
    velg(k, 213)
    h = k.get("/stemplinger/18000").get_data(as_text=True)                # case 3: courceid på løperen
    assert "Mangler 2. post" in h and "ikke justert" in h
    assert k.get("/stemplinger/999999").status_code == 404

def test_stemplinger_uten_data(k):
    velg(k, 214)
    h = k.get("/stemplinger/17166").get_data(as_text=True)               # ingen stemplinger og ingen løype
    assert "Ingen stemplinger registrert" in h and "Ingen poster er definert" in h


def test_stemplinger_viser_tider_ogsaa_med_desimaler(k):
    velg(k, 214)
    with appmod.app.app_context():
        c = db.conn(); c.cursor().execute("UPDATE names SET codesandtimes='122 424.9, 121 538, 120 615, sjekk 99' WHERE id=17159"); c.commit()
    h = k.get("/stemplinger/17159").get_data(as_text=True)
    assert "7:04" in h and "8:58" in h and "10:15" in h        # desimaler kuttes


def test_stemplinger_marker_raden_ved_retur_og_har_ingen_rediger_knapp(k):
    velg(k, 214)
    h = k.get("/stemplinger/17159").get_data(as_text=True)
    assert "Rediger deltaker" not in h and "</p>.</p>" not in h and "\n.</p>" not in h
    liste = k.get("/deltakere").get_data(as_text=True)
    assert 'id="r17159" class="table-success"' in liste


def _sett_inn_navn(navn):
    with appmod.app.app_context():
        c = db.conn()
        cur = c.cursor()
        # som i den ekte basen: utf8mb3 med general_ci, der å = a
        cur.execute("ALTER TABLE names CONVERT TO CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci")
        cur.execute("DELETE FROM names WHERE raceid = 214")
        for i, n in enumerate(navn):
            cur.execute("INSERT INTO names (id, name, club, classid, ecardno, status, raceid) "
                        "VALUES (%s, %s, 'Klubb', 1, %s, 'I', 214)", (90000 + i, n, 100000 + i))
        c.commit()


def test_norsk_sortering_og_soek(k):
    velg(k, 214)
    _sett_inn_navn(["Åse Berg", "Anna Berg", "Ærlig Hansen", "Zoe Nes", "Øystein Dal", "Ola Nes", "aud Berg"])
    h = k.get("/deltakere?sort=navn").get_data(as_text=True)
    ps = [h.index(n) for n in ["Anna Berg", "aud Berg", "Ola Nes", "Zoe Nes", "Ærlig Hansen", "Øystein Dal", "Åse Berg"]]
    assert ps == sorted(ps), "A–Z først, så Æ, Ø, Å"
    h = k.get("/deltakere?q=%C3%A5").get_data(as_text=True)               # å
    assert "Åse Berg" in h and "Anna Berg" not in h and "aud Berg" not in h
    h = k.get("/deltakere?q=a").get_data(as_text=True)
    assert "Anna Berg" in h and "aud Berg" in h and "Åse Berg" not in h


def test_listen_viser_alle_over_500(k):
    velg(k, 214)
    _sett_inn_navn([f"Løper {i:04d}" for i in range(750)])
    h = k.get("/deltakere").get_data(as_text=True)
    assert h.count('id="r9') == 750


def test_sokefeltet_har_eget_kryss(k):
    velg(k, 214)
    h = k.get("/deltakere").get_data(as_text=True)
    assert 'id="sokekryss"' in h and 'id="sokefelt"' in h


def test_avbryt_fra_redigering_markerer_raden(k):
    velg(k, 214)
    k.get("/deltaker/17159")                                  # åpner skjemaet, så Avbryt = tilbake til listen
    liste = k.get("/deltakere").get_data(as_text=True)
    assert 'id="r17159" class="table-success"' in liste
    assert 'class="table-success"' not in k.get("/deltakere").get_data(as_text=True)    # bare én gang
