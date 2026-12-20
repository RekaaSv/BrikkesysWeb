"""Brikkesys løpskontor: redigering av påmeldinger (names) fra nettleser. Kun lokalt nett."""
import json
import os
import secrets
import time
from datetime import datetime, date, timedelta

import pymysql
from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)
from itsdangerous import BadSignature, URLSafeSerializer

import db
import regler
import stemplinger as stp

app = Flask(__name__)
app.secret_key = os.environ.get("BRIKKESYS_SECRET") or secrets.token_hex(32)
app.teardown_appcontext(db.lukk)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=14)
LOGG = os.environ.get("BRIKKESYS_WEBLOG", "brikkesys_web_endringer.log")
_ser = URLSafeSerializer(app.secret_key, salt="gamle-verdier")

STATUS = {"A": "OK", "C": "Omstart", "D": "DSQ", "E": "Brutt", "I": "Påmeldt", "N": "DNS",
          "X": "Arrangør", "S": "Savnet", "R": "Avlest", "H": "Startet", "W": "Påmeldt web",
          "V": "Avmeldt", "Q": "Ubekreftet tid", "P": "Deltatt"}
APNE_STATUS = [(k, STATUS[k]) for k in "IWHENXSP"]
SORT = {"navn": "n.name", "klasse": "c.name", "klubb": "n.club", "brikke": "n.ecardno",
        "startnr": "n.startnr", "start": "n.starttime", "status": "n.status"}
TEKSTKOLONNER = {"navn", "klasse", "klubb"}
AKTIV = ("I", "W", "H")

NB_COLLATION = "utf8mb4_nb_0900_ai_ci"      # norsk: æ, ø, å er egne bokstaver sist i alfabetet, store/små like
_nb_ok = None


def nb(kolonne):
    """Pakker en tekstkolonne slik at sortering og søk følger norske regler (å er ikke a).

    Basen bruker ofte utf8mb3_general_ci, der å = a. Finnes ikke den norske sammenligningen (f.eks. MariaDB),
    brukes kolonnen uendret.
    """
    global _nb_ok
    if _nb_ok is None:
        _nb_ok = db.hent_en("SHOW COLLATION WHERE Collation = %s", (NB_COLLATION,)) is not None
    return f"CONVERT({kolonne} USING utf8mb4) COLLATE {NB_COLLATION}" if _nb_ok else kolonne


@app.context_processor
def felles():
    return dict(STATUS=STATUS, valgt_lop=valgt_lop(), modus=session.get("modus", "rediger"),
                loop_index=lambda lst, k: [x[0] for x in lst].index(k) + 1)


def valgt_lop():
    rid = session.get("raceid")
    if rid is None:
        r = db.hent_en("SELECT id, name, racedate FROM races ORDER BY racedate DESC, id DESC LIMIT 1")
        return r
    return db.hent_en("SELECT id, name, racedate FROM races WHERE id = %s", (rid,))


def csrf_ok():
    return secrets.compare_digest(request.form.get("csrf", ""), session.get("csrf", "x"))


@app.before_request
def sikre():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST" and not csrf_ok():
        abort(400, "Ugyldig skjema-token. Last siden på nytt.")


def logg(hva, name_id, gamle, nye, ok):
    linje = dict(tid=datetime.now().isoformat(timespec="seconds"), ip=request.remote_addr,
                 hva=hva, id=name_id, gamle=gamle, nye=nye, ok=ok)
    try:
        with open(LOGG, "a", encoding="utf-8") as f:
            f.write(json.dumps(linje, ensure_ascii=False, default=str) + "\n")
    except OSError:
        app.logger.exception("Kunne ikke skrive endringslogg")


@app.route("/")
def index():
    return redirect(url_for("deltakere"))


@app.route("/lop", methods=["GET", "POST"])
def lop():
    if request.method == "POST":
        rid = request.form.get("raceid", type=int)
        if rid and db.hent_en("SELECT id FROM races WHERE id=%s", (rid,)):
            session.permanent = True
            session["raceid"] = rid
        return redirect(url_for("deltakere"))
    race = db.hent("SELECT id, name, racedate FROM races ORDER BY racedate DESC, id DESC")
    return render_template("lop.html", race=race)


def tolk_sort(s):
    """'klubb,-navn' -> [('klubb','opp'),('navn','ned')]; kun kjente kolonner, ingen duplikater."""
    ut, sett = [], set()
    for t in (s or "").split(","):
        t = t.strip()
        ned = t.startswith("-")
        k = t.lstrip("-")
        if k in SORT and k not in sett:
            sett.add(k)
            ut.append((k, "ned" if ned else "opp"))
    return ut or [("navn", "opp")]


def _liste(q, sortering):
    lop_ = valgt_lop()
    if not lop_:
        return lop_, []
    sql = ("SELECT n.id, n.name, n.club, n.ecardno, n.startnr, n.starttime, n.status, "
           "n.courceid, n.invoicelevel, c.name AS klasse FROM names n LEFT JOIN classes c ON c.id = n.classid "
           "WHERE n.raceid = %s")
    p = [lop_["id"]]
    q = (q or "").strip()
    if q:
        if q.isdigit():
            # brikkenr: delsøk på siffer (f.eks. de siste sifrene)
            sql += f" AND (CAST(n.ecardno AS CHAR) LIKE %s OR {nb('n.name')} LIKE %s)"
            p += [f"%{q}%", f"%{q}%"]
        else:
            esc = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            sql += f" AND {nb('n.name')} LIKE %s"
            p.append(f"%{esc}%")
    order = ", ".join(f"{nb(SORT[k]) if k in TEKSTKOLONNER else SORT[k]} {'DESC' if r == 'ned' else 'ASC'}"
                      for k, r in sortering)
    if "navn" not in dict(sortering):
        order += f", {nb('n.name')} ASC"
    sql += f" ORDER BY {order}"
    rader = db.hent(sql, p)
    niv = _prisnivaer(lop_["id"])
    for r in rader:
        m = r["invoicelevel"] or 0
        r["priser"] = ", ".join(n["name"] for n in niv if m & n["bitmask"])
    return lop_, rader


MAL = "ADERQP"          # i mål
IKKE_LOPER = "NXV"


def _tellere(raceid):
    r = db.hent("SELECT status, COUNT(*) AS n FROM names WHERE raceid = %s GROUP BY status", (raceid,))
    per = {x["status"]: x["n"] for x in r}
    loper = sum(n for s, n in per.items() if s not in IKKE_LOPER)
    i_mal = sum(n for s, n in per.items() if s in MAL)
    return dict(loper=loper, startet=per.get("H", 0), i_mal=i_mal, ute=loper - i_mal)


@app.route("/deltakere")
def deltakere():
    if request.args.get("modus") in ("rediger", "stemplinger"):
        session["modus"] = request.args["modus"]
    if "q" in request.args or "sort" in request.args:
        q, sort_arg = request.args.get("q", ""), request.args.get("sort", "navn")
        session["liste"] = {"q": q, "sort": sort_arg}
    else:
        sist = session.get("liste", {})
        q, sort_arg = sist.get("q", ""), sist.get("sort", "navn")
    sortering = tolk_sort(sort_arg)
    sort = ",".join(("-" if r == "ned" else "") + k for k, r in sortering)
    lop_, rader = _liste(q, sortering)
    htmx = bool(request.headers.get("HX-Request"))
    mal = "_rader.html" if htmx else "liste.html"
    sist = None if htmx else session.pop("sist_id", None)
    tellere = _tellere(lop_["id"]) if (lop_ and not htmx) else None
    return render_template(mal, rader=rader, sist_id=sist, tellere=tellere, q=q, sort=sort, sortering=dict(sortering),
                           sorteringsliste=sortering, lop=lop_)


def _hent_deltaker(name_id):
    return db.hent_en("SELECT * FROM names WHERE id = %s", (name_id,))


def _fra_eventor(name_id):
    return db.hent_en("SELECT 1 AS x FROM eventor_personid WHERE bid = %s LIMIT 1", (name_id,)) is not None


def _prisnivaer(raceid):
    """Navngitte priselementer for løpet (bitmask, navn, beskrivelse, pris)."""
    return db.hent("SELECT bitmask, name, description, price FROM invoicelevels "
                   "WHERE raceid = %s AND name IS NOT NULL AND name <> '' ORDER BY bitmask", (raceid,))


def _klasser(raceid):
    return db.hent("SELECT id, name, invoicelevel, timecalculation FROM classes WHERE raceid = %s AND cource = 0 "
                   "ORDER BY sortorder, name", (raceid,))


def _brikkekonflikt(raceid, ecardno, selv):
    if not ecardno:
        return []
    return db.hent("SELECT id, name, status FROM names WHERE raceid=%s AND ecardno=%s AND id<>%s "
                   "AND status IN ('I','W','H')", (raceid, ecardno, selv))


def _tid_str(dt):
    return dt.strftime("%H:%M:%S") if dt else ""


def _skjema(rad, melding=None, feil=None, verdier=None, konflikt=None, kode=200):
    gamle = {k: rad[k] for k in ("name", "club", "classid", "ecardno", "status", "starttime", "courceid", "invoicelevel")}
    valgt_maske = (rad["invoicelevel"] or 0) if not verdier or verdier.get("pris_aktiv") != "1" else \
        sum(int(x) for x in verdier.getlist("pris") if x.isdigit())
    nivaer = [dict(n, valgt=bool(valgt_maske & n["bitmask"])) for n in _prisnivaer(rad["raceid"])]
    token = _ser.dumps({k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in gamle.items()})
    return render_template("rediger.html", rad=rad, klasser=_klasser(rad["raceid"]),
                           token=token, apne=rad["status"] in regler.APEN, apne_status=APNE_STATUS,
                           melding=melding, feil=feil or [], v=verdier, konflikt=konflikt,
                           starttid=_tid_str(rad["starttime"]),
                           navn_last=_fra_eventor(rad["id"]), nivaer=nivaer,
                           klasse_last=rad["courceid"] is not None), kode


@app.route("/forslag")
def forslag():
    """Ett forslag (mest brukte) som begynner med det som er skrevet. Brukes til inline-fullføring."""
    felt = {"name": "name", "club": "club"}.get(request.args.get("felt"))
    q = request.args.get("q", "")
    if not felt or len(q.strip()) < 2:
        return {"forslag": ""}
    esc = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    r = db.hent_en(f"SELECT `{felt}` AS v, COUNT(*) AS n FROM names WHERE {nb(f'`{felt}`')} LIKE %s "
                   f"AND `{felt}` <> '' GROUP BY `{felt}` ORDER BY n DESC, `{felt}` LIMIT 1", (esc + "%",))
    return {"forslag": r["v"] if r else ""}


@app.route("/deltaker/<int:name_id>", methods=["GET", "POST"])
def deltaker(name_id):
    rad = _hent_deltaker(name_id)
    if not rad:
        abort(404)
    if request.method == "GET":
        session["sist_id"] = name_id                    # raden markeres også ved Avbryt tilbake til listen
        return _skjema(rad)

    # --- POST ---
    try:
        gt = _ser.loads(request.form.get("gamle", ""))
    except BadSignature:
        abort(400, "Ugyldig skjema.")
    gamle = dict(gt)
    if gamle.get("starttime"):
        gamle["starttime"] = datetime.fromisoformat(gamle["starttime"])
    f = request.form
    apen = gamle["status"] in regler.APEN
    nye = {"name": f.get("name", "").strip(), "club": f.get("club", "").strip()}
    feil = []
    if _fra_eventor(name_id):          # importert fra Eventor: navn kan ikke endres
        nye["name"] = gamle["name"]
    if gamle["name"] and not nye["name"]:
        feil.append("Navn kan ikke være tomt.")
    for felt in ("name", "club"):
        if len(nye[felt]) > 80:
            feil.append(f"{felt} er for langt (maks 80 tegn).")
    if apen:
        nye["status"] = f.get("status", gamle["status"])
        nye["classid"] = gamle["classid"]
        if gamle["courceid"] is None:
            ny_k = f.get("classid", type=int)
            if ny_k is not None and not db.hent_en(
                    "SELECT id FROM classes WHERE id=%s AND raceid=%s AND cource=0", (ny_k, rad["raceid"])):
                feil.append("Ugyldig klasse for dette løpet.")
            nye["classid"] = ny_k
        e = f.get("ecardno", "").strip()
        if e and not e.isdigit():
            feil.append("Brikkenr må være et tall.")
            nye["ecardno"] = gamle["ecardno"]
        else:
            nye["ecardno"] = int(e) if e else None
        t = f.get("starttid", "").strip()
        if t:
            try:
                tt = datetime.strptime(t, "%H:%M:%S" if t.count(":") == 2 else "%H:%M").time()
                dato = (gamle["starttime"].date() if gamle["starttime"] else None) or \
                    (db.hent_en("SELECT racedate FROM races WHERE id=%s", (rad["raceid"],)) or {}).get("racedate") \
                    or date.today()
                if isinstance(dato, datetime):
                    dato = dato.date()
                nye["starttime"] = datetime.combine(dato, tt)
            except ValueError:
                feil.append("Starttid må være tt:mm eller tt:mm:ss.")
                nye["starttime"] = gamle["starttime"]
        else:
            nye["starttime"] = None
    # priselementer kan endres uavhengig av status, men bare etter aktivt valg i popup
    nye["invoicelevel"] = gamle["invoicelevel"]
    if f.get("pris_aktiv") == "1":
        kjente = {n["bitmask"] for n in _prisnivaer(rad["raceid"])}
        valgt = {int(x) for x in f.getlist("pris") if x.isdigit()} & kjente
        skjult = (gamle["invoicelevel"] or 0) & ~sum(kjente)     # bits uten navn røres ikke
        nye["invoicelevel"] = skjult | sum(valgt)
    gammel_for_regler = dict(gamle)
    feil += regler.valider(gammel_for_regler, nye) if not feil else []
    if feil:
        return _skjema(rad, feil=feil, verdier=f, kode=422)

    # brikkekonflikt: advarsel som må bekreftes
    if "ecardno" in nye and nye["ecardno"] != gamle["ecardno"] and nye["status"] in AKTIV and not f.get("bruk_likevel"):
        k = _brikkekonflikt(rad["raceid"], nye["ecardno"], name_id)
        if k:
            return _skjema(rad, verdier=f, konflikt=k)

    try:
        ok = regler.oppdater_deltaker(db.conn(), name_id, gamle, nye)
    except pymysql.MySQLError as e:
        db.conn().rollback()
        logg("feil", name_id, gamle, nye, False)
        return _skjema(_hent_deltaker(name_id), feil=[f"Databasefeil: {e.args[-1] if e.args else e}"], verdier=f, kode=500)
    logg("endre", name_id, gamle, nye, ok)
    if not ok:
        return _skjema(_hent_deltaker(name_id), kode=409, feil=[
            "Noen andre har endret denne deltakeren (eller Brikkesys har gjort det) mens du redigerte. "
            "Skjemaet er lastet på nytt med gjeldende verdier. Kontroller og prøv igjen."])
    flash("Lagret.")
    session["sist_id"] = name_id
    return redirect(url_for("deltakere"))


# ---------------------------------------------------------------- resultater
@app.template_filter("tid")
def _tid(v):
    """TIME (timedelta) -> m:ss eller t:mm:ss."""
    if v is None:
        return ""
    s = int(v.total_seconds())
    t, rest = divmod(s, 3600)
    m, sek = divmod(rest, 60)
    return f"{t}:{m:02d}:{sek:02d}" if t else f"{m}:{sek:02d}"


@app.template_filter("diff")
def _diff(v):
    if v is None:
        return ""
    return "+" + _tid(v)


def _klasseoversikt(raceid):
    r = db.hent(
        "SELECT c.id, c.name, c.sortorder, "
        "COALESCE(SUM(n.status NOT IN ('N','X','V')), 0) AS loper, "
        "COALESCE(SUM(n.status IN ('A','D','E','R','Q','P')), 0) AS i_mal, "
        "COALESCE(SUM(n.status = 'H'), 0) AS underveis, "
        "COALESCE(SUM(n.teamno IS NOT NULL), 0) AS lagrader "
        "FROM classes c LEFT JOIN names n ON n.classid = c.id AND n.raceid = c.raceid "
        "WHERE c.raceid = %s AND c.cource = 0 GROUP BY c.id, c.name, c.sortorder "
        "ORDER BY c.sortorder, c.name", (raceid,))
    for k in r:
        k["loper"], k["i_mal"], k["lagrader"] = int(k["loper"]), int(k["i_mal"]), int(k["lagrader"])
        k["underveis"] = int(k["underveis"])
        k["ute"] = k["loper"] - k["i_mal"]
        k["ferdig"] = k["loper"] > 0 and k["ute"] == 0
    return r


def _resultatrader(raceid, klasse_ids):
    if not klasse_ids:
        return {}
    ph = ", ".join(["%s"] * len(klasse_ids))
    rader = db.hent(
        "SELECT n.id, n.classid, n.name, n.club, n.starttime, n.time, n.status, "
        "CAST(IF(n.status = 'A', RANK() OVER (PARTITION BY n.classid ORDER BY n.status, n.time), NULL) AS UNSIGNED) AS plass, "
        "TIMEDIFF(n.time, MIN(n.time) OVER (PARTITION BY n.classid ORDER BY n.status, n.time)) AS diff "
        f"FROM names n WHERE n.raceid = %s AND n.classid IN ({ph}) AND n.status NOT IN ('N','X','V') "
        "ORDER BY n.classid, n.status, n.time, n.starttime, n.name", [raceid] + list(klasse_ids))
    per = {}
    for r in rader:
        per.setdefault(r["classid"], []).append(r)
    return per


@app.route("/resultater")
def resultater():
    """Klasseoversikt med avkryssing. Selve resultatene vises i ny fane (/resultater/vis)."""
    lop_ = valgt_lop()
    if not lop_:
        abort(404)
    oversikt = _klasseoversikt(lop_["id"])
    sum_ = dict(loper=sum(k["loper"] for k in oversikt), i_mal=sum(k["i_mal"] for k in oversikt),
                underveis=sum(k["underveis"] for k in oversikt), ute=sum(k["ute"] for k in oversikt))
    return render_template("resultater.html", lop=lop_, oversikt=oversikt, sum=sum_)


@app.route("/resultater/vis")
def resultater_vis():
    """Resultater for valgte klasser, uten menyer, egnet for utskrift."""
    lop_ = valgt_lop()
    if not lop_:
        abort(404)
    valgt = set(request.args.getlist("klasse", type=int))
    topp = request.args.get("topp", type=int)
    if topp is not None and topp < 1:
        topp = None
    nyside = request.args.get("nyside") == "1"
    vis = [k for k in _klasseoversikt(lop_["id"]) if k["id"] in valgt and (k["loper"] > 0 or k["lagrader"] > 0)]
    per = _resultatrader(lop_["id"], [k["id"] for k in vis if k["lagrader"] == 0])
    blokker = []
    for k in vis:
        rader = per.get(k["id"], [])
        if topp:
            rader = [r for r in rader if r["plass"] is not None and r["plass"] <= topp]
        blokker.append(dict(klasse=k, rader=rader, stafett=k["lagrader"] > 0))
    return render_template("resultater_vis.html", lop=lop_, blokker=blokker, topp=topp, nyside=nyside)


# ---------------------------------------------------------------- stemplinger (diskkontroll)
STEMPLING_SQL = (
    "SELECT n.id, n.name, n.club, n.status, n.ecardno, n.starttime, n.nulltime, n.time, n.codesandtimes, n.raceid, "
    "n.classid, cl.name AS klasse, cl.starttime AS klassestart, "
    "COALESCE(n.timecalculation, cl.timecalculation, r.timecalculation) AS timecalculation, "
    "COALESCE(co.name, co2.name, cl.name) AS loypenavn, "
    "COALESCE(NULLIF(co.codes, ''), NULLIF(co2.codes, ''), NULLIF(cl.codes, '')) AS loypekoder "
    "FROM names n JOIN races r ON r.id = n.raceid "
    "LEFT JOIN classes cl ON cl.id = n.classid "
    "LEFT JOIN classcource cc ON cc.raceid = r.id AND cc.classid = cl.id AND cc.auto_cource_recognition = 0 "
    "LEFT JOIN classes co2 ON co2.id = cc.courceid AND co2.cource = 1 "
    "LEFT JOIN classes co ON co.id = n.courceid AND co.cource = 1 "
    "WHERE n.id = %s")


@app.route("/stemplinger/<int:name_id>")
def stemplinger(name_id):
    """Løypas poster og løperens stemplinger side om side."""
    r = db.hent_en(STEMPLING_SQL, (name_id,))
    if not r:
        abort(404)
    session["sist_id"] = name_id                       # raden markeres ved retur til listen
    loype = stp.parse_loype(r["loypekoder"])
    stempl, _avlesing = stp.skill_avlesing(stp.parse_stemplinger(r["codesandtimes"]), loype)
    start = stp.sek_paa_dagen(r["starttime"] if r["starttime"] is not None else r["klassestart"])
    just, merknad = stp.tidsjustering(r["timecalculation"], stp.sek_paa_dagen(r["nulltime"]), start)
    rader = stp.flett(loype, stempl, just)
    for x in rader:
        x["tidtekst"] = stp.tidtekst(x["tid"]) if x["tid"] is not None else (x["raa"] or "")
    antall_mangler = sum(1 for x in rader if x["type"] == "mangler")
    antall_ekstra = sum(1 for x in rader if x["type"] == "ekstra")
    return render_template("stemplinger.html", r=r, rader=rader, loype=loype, stempl=stempl, merknad=merknad,
                           mangler=antall_mangler, ekstra=antall_ekstra,
                           lopertid=stp.tidtekst(int(r["time"].total_seconds())) if r["time"] is not None else "")


# ---------------------------------------------------------------- brikkehistorikk
def _brikkelengde(raceid):
    """Brikketype løpet bruker (antall siffer, vanligst i løpet), eller None hvis ingen brikker ennå."""
    r = db.hent_en("SELECT CHAR_LENGTH(CAST(ecardno AS CHAR)) AS lengde, COUNT(*) AS n FROM names "
                   "WHERE raceid = %s AND ecardno IS NOT NULL AND ecardno > 0 "
                   "GROUP BY lengde ORDER BY n DESC LIMIT 1", (raceid,))
    return r["lengde"] if r else None


@app.route("/brikkehistorikk")
def brikkehistorikk():
    """Brikker en person har brukt tidligere (samme navn), nyeste først, av samme type (6/7 siffer) som løpet."""
    navn = request.args.get("name", "").strip()
    lop_ = valgt_lop()
    if not navn or not lop_:
        return {"brikker": [], "siffer": None}
    lengde = _brikkelengde(lop_["id"])
    sql = ("SELECT n.ecardno, MAX(r.racedate) AS siste, "
           "SUBSTRING_INDEX(GROUP_CONCAT(n.club ORDER BY r.racedate DESC, n.id DESC SEPARATOR '|'), '|', 1) AS klubb "
           "FROM names n JOIN races r ON r.id = n.raceid "
           "WHERE n.name = %s AND n.ecardno IS NOT NULL AND n.ecardno > 0")
    p = [navn]
    if lengde:
        sql += " AND CHAR_LENGTH(CAST(n.ecardno AS CHAR)) = %s"
        p.append(lengde)
    sql += " GROUP BY n.ecardno ORDER BY siste DESC, n.ecardno DESC LIMIT 10"
    rader = db.hent(sql, p)
    return {"siffer": lengde, "brikker": [
        {"brikke": r["ecardno"], "klubb": r["klubb"] or "",
         "dato": r["siste"].strftime("%d.%m.%Y") if r["siste"] else ""} for r in rader]}


# ---------------------------------------------------------------- ny påmelding
def _klasse(raceid, classid):
    if classid is None:
        return None
    return db.hent_en("SELECT id, name, invoicelevel, timecalculation FROM classes "
                      "WHERE id = %s AND raceid = %s AND cource = 0", (classid, raceid))


def _ny_skjema(lop_, f=None, feil=None, konflikt=None, dublett=None, kode=200):
    nonces = session.setdefault("ny_nonces", [])
    nonce = secrets.token_hex(8)
    nonces.append(nonce)
    session["ny_nonces"] = nonces[-10:]
    nivaer = _prisnivaer(lop_["id"])
    if f is not None:
        klasse = _klasse(lop_["id"], f.get("classid", type=int))
        maske = sum(int(x) for x in f.getlist("pris") if x.isdigit()) if f.get("pris_aktiv") == "1" \
            else int((klasse or {}).get("invoicelevel") or 0)
    else:
        maske = 0
    rad = dict(id=None, name="", club="", classid=None, ecardno=None, status="I", starttime=None,
               courceid=None, invoicelevel=0, raceid=lop_["id"])
    nivaer = [dict(n, valgt=bool(maske & n["bitmask"])) for n in nivaer]
    return render_template("rediger.html", ny=True, rad=rad, klasser=_klasser(lop_["id"]), token="",
                           nonce=nonce, apne=True, apne_status=[("I", STATUS["I"])], melding=None,
                           feil=feil or [], v=f, konflikt=konflikt, dublett=dublett, starttid="",
                           navn_last=False, nivaer=nivaer, klasse_last=False), kode


@app.route("/ny", methods=["GET", "POST"])
def ny_paamelding():
    lop_ = valgt_lop()
    if not lop_:
        abort(404)
    if request.method == "GET":
        return _ny_skjema(lop_)
    f = request.form
    nonce = f.get("nonce", "")
    if nonce not in session.get("ny_nonces", []):
        flash("Påmeldingen er allerede lagret (eller skjemaet er utløpt).")
        return redirect(url_for("deltakere"))
    navn, klubb = f.get("name", "").strip(), f.get("club", "").strip()
    feil = []
    if not navn:
        feil.append("Navn må fylles ut.")
    if len(navn) > 80 or len(klubb) > 80:
        feil.append("Navn og klubb kan ha maks 80 tegn.")
    klasse = _klasse(lop_["id"], f.get("classid", type=int))
    if klasse is None:
        feil.append("Velg klasse.")
    e = f.get("ecardno", "").strip()
    if e and not e.isdigit():
        feil.append("Brikkenr må være et tall.")
    ecardno = int(e) if e.isdigit() else None
    starttime = None
    t = f.get("starttid", "").strip()
    if t:
        try:
            tt = datetime.strptime(t, "%H:%M:%S" if t.count(":") == 2 else "%H:%M").time()
            dato = lop_["racedate"]
            if isinstance(dato, datetime):
                dato = dato.date()
            starttime = datetime.combine(dato or date.today(), tt)
        except ValueError:
            feil.append("Starttid må være tt:mm eller tt:mm:ss.")
    if feil:
        return _ny_skjema(lop_, f, feil=feil, kode=422)
    # advarsler som må bekreftes
    if not f.get("bruk_likevel"):
        konflikt = _brikkekonflikt(lop_["id"], ecardno, 0)
        dublett = db.hent("SELECT id, name, club FROM names WHERE raceid=%s AND name=%s AND status <> 'V'",
                          (lop_["id"], navn))
        if konflikt or dublett:
            return _ny_skjema(lop_, f, konflikt=konflikt, dublett=dublett)
    # priselementer: fra klassen, eller valgt i popup
    kjente = {n["bitmask"] for n in _prisnivaer(lop_["id"])}
    fra_klasse = int(klasse["invoicelevel"] or 0)
    if f.get("pris_aktiv") == "1":
        valgt = {int(x) for x in f.getlist("pris") if x.isdigit()} & kjente
        pris = (fra_klasse & ~sum(kjente)) | sum(valgt)
    else:
        pris = fra_klasse
    # timecalculation: fra klassen, ellers fra løpet
    tc = klasse["timecalculation"]
    if tc is None:
        tc = (db.hent_en("SELECT timecalculation FROM races WHERE id=%s", (lop_["id"],)) or {}).get("timecalculation")
    sql = ("INSERT INTO names (name, club, classid, ecardno, starttime, status, raceid, invoicelevel, timecalculation) "
           "VALUES (%s, %s, %s, %s, %s, 'I', %s, %s, %s)")
    par = (navn, klubb, klasse["id"], ecardno, starttime, lop_["id"], pris, tc)
    try:
        with db.conn().cursor() as cur:
            cur.execute(sql, par)
            ny_id = cur.lastrowid
        db.conn().commit()
    except pymysql.MySQLError as ex:
        db.conn().rollback()
        logg("ny-feil", None, None, dict(zip(("name", "club", "classid", "ecardno"), par)), False)
        return _ny_skjema(lop_, f, feil=[f"Databasefeil: {ex.args[-1] if ex.args else ex}"], kode=500)
    session["ny_nonces"] = [x for x in session.get("ny_nonces", []) if x != nonce]
    logg("ny", ny_id, None, dict(name=navn, club=klubb, classid=klasse["id"], ecardno=ecardno,
                                 starttime=starttime, invoicelevel=pris, timecalculation=tc), True)
    flash("Påmelding lagt til.")
    session["sist_id"] = ny_id
    sist = session.get("liste", {})
    session["liste"] = {"q": "", "sort": sist.get("sort", "navn")}
    return redirect(url_for("deltakere"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
