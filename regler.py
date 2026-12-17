"""Regler for hva kontoret kan endre på en rad i names, ut fra Endringsmatrise.xlsx."""

# Statusgrupper fra matrisen (alle 14 statuskodene er dekket)
LAAST = set("RADQC")        # har resultat eller er avlest: bare navn/klubb kan endres
AVMELDT = {"V"}             # avmeldt: bare navn/klubb kan endres, ingen statusendring
APEN = set("EINXSHWP")      # alt annet: klasse, brikke og status kan også endres

FELT_ALLTID = {"name", "club", "invoicelevel"}
FELT_APEN = {"classid", "ecardno", "status", "starttime"}
ALLE_FELT = FELT_ALLTID | FELT_APEN


def endrede_felt(gamle, nye):
    """Bare feltene der ny verdi faktisk er forskjellig fra det brukeren så."""
    ukjente = set(nye) - ALLE_FELT
    if ukjente:
        raise ValueError(f"Felt som ikke kan endres fra weben: {sorted(ukjente)}")
    return [f for f in nye if nye[f] != gamle.get(f)]


def valider(gamle, nye):
    """Returnerer liste med feilmeldinger. Tom liste = endringen er tillatt."""
    feil = []
    endret = endrede_felt(gamle, nye)
    gammel_status = gamle["status"]
    if gammel_status not in APEN:
        for f in endret:
            if f in FELT_APEN:
                feil.append(f"Kan ikke endre {f} når status er {gammel_status}.")
    elif "status" in endret and nye["status"] not in APEN:
        feil.append(f"Kan ikke sette status {nye['status']} fra weben.")
    # courceid er satt på stafetter og fellesstart med gaflinger: aldri endre klasse der.
    if "classid" in endret and gamle.get("courceid") is not None:
        feil.append("Klasse kan ikke endres for løpere med løype satt (stafett/gaffel).")
    return feil


def bygg_update(name_id, gamle, nye):
    """Bygger ett UPDATE som bare treffer hvis raden fortsatt er slik brukeren så den.
    Returnerer (sql, params), eller None hvis ingenting er endret."""
    feil = valider(gamle, nye)
    if feil:
        raise ValueError(" ".join(feil))
    felt = endrede_felt(gamle, nye)
    if not felt:
        return None
    sett = ", ".join(f"`{f}` = %s" for f in felt)
    sjekk = " AND ".join(f"`{f}` <=> %s" for f in felt)
    sql = f"UPDATE names SET {sett} WHERE id = %s AND {sjekk}"
    params = [nye[f] for f in felt] + [name_id] + [gamle[f] for f in felt]
    # Endres klasse/brikke/starttid/status: avvis hvis en avlesning har endret status i mellomtiden.
    if any(f in FELT_APEN for f in felt) and "status" not in felt:
        sql += " AND status = %s"
        params.append(gamle["status"])
    # Klassebytte: avvis hvis courceid er satt i mellomtiden.
    if "classid" in felt:
        sql += " AND courceid IS NULL"
    return sql, params


def oppdater_deltaker(conn, name_id, gamle, nye):
    """True hvis oppdatert. False = noen andre rørte raden (vis den på nytt)."""
    bygget = bygg_update(name_id, gamle, nye)
    if bygget is None:
        return True
    sql, params = bygget
    with conn.cursor() as cur:
        cur.execute(sql, params)
        ok = cur.rowcount == 1
    conn.commit()
    return ok
