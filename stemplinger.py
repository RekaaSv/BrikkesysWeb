"""Strekklapp-logikk: fletter løypas poster og løperens stemplinger. Ingen databasetilgang."""
from datetime import datetime, timedelta


def sek_paa_dagen(v):
    """datetime / timedelta / time -> sekunder siden midnatt (None hvis tom)."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.hour * 3600 + v.minute * 60 + v.second
    if isinstance(v, timedelta):
        return int(v.total_seconds())
    if hasattr(v, "hour"):
        return v.hour * 3600 + v.minute * 60 + v.second
    return None


def parse_loype(s):
    """'122 121 120' -> ['122', '121', '120']"""
    return (s or "").split()


def _sekunder(v):
    """'424' -> 424, '424.7' -> 424. Ikke tolkbar verdi -> None."""
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return int(float(v))
    except ValueError:
        return None


def parse_stemplinger(s):
    """'122 424, 121 538' -> [('122', 424), ('121', 538)].

    Format i databasen: komma mellom gruppene, blank mellom kode og sekunder. Gruppene uten komma
    ('122 424 121 538') leses også, som par. Tiden er heltall sekunder (desimaler kuttes); verdier som ikke
    kan tolkes beholdes som tekst. Ufullstendige grupper ignoreres.
    """
    ut = []
    for gruppe in (s or "").split(","):
        d = gruppe.split()
        for i in range(0, len(d) - 1, 2):
            sek = _sekunder(d[i + 1])
            ut.append((d[i], sek if sek is not None else d[i + 1]))
    return ut


AVLESNING_FRA_KODE = 250      # siste stempling med kode >= 250 er selve avlesingen av brikken


def skill_avlesing(stemplinger, loype):
    """Fjerner avlesingsstemplingen (siste par, kode >= 250, ikke i løypa). Returnerer (stemplinger, avlesing|None)."""
    if stemplinger:
        kode, sek = stemplinger[-1]
        if kode.isdigit() and int(kode) >= AVLESNING_FRA_KODE and kode not in loype:
            return stemplinger[:-1], (kode, sek)
    return stemplinger, None


def tidsjustering(timecalculation, nulltid_sek, starttid_sek):
    """(justering i sekunder, merknad). Brikketid (B): ingen justering. Ellers nulltid - starttid."""
    if timecalculation == "B":
        return 0, None
    if nulltid_sek is None or starttid_sek is None:
        return 0, "Nulltid eller starttid mangler, så tidene er ikke justert."
    return nulltid_sek - starttid_sek, None


def flett(loype, stemplinger, justering=0):
    """Rader (post, kode, tid, type) i løypas rekkefølge og stemplingsrekkefølge.

    type: 'ok' (post med tid), 'mangler' (post uten tid), 'ekstra' (tid uten post i løypa).
    maal: True på løypas siste post (målposten), uansett kode.
    Stemplinger som kommer senere i løypa enn forventet gjør at poster imellom markeres som manglende.
    """
    rader = []
    j = 0
    for kode, sek in stemplinger:
        tid = sek + justering if isinstance(sek, int) else None
        raa = sek if isinstance(sek, str) else None
        k = next((i for i in range(j, len(loype)) if loype[i] == kode), None)
        if k is None:
            rader.append(dict(post=None, kode=kode, tid=tid, raa=raa, type="ekstra", maal=False))
            continue
        for i in range(j, k):
            rader.append(dict(post=i + 1, kode=loype[i], tid=None, raa=None, type="mangler", maal=i == len(loype) - 1))
        rader.append(dict(post=k + 1, kode=kode, tid=tid, raa=raa, type="ok", maal=k == len(loype) - 1))
        j = k + 1
    for i in range(j, len(loype)):
        rader.append(dict(post=i + 1, kode=loype[i], tid=None, raa=None, type="mangler", maal=i == len(loype) - 1))
    return rader


def tidtekst(sek):
    """Sekunder -> m:ss eller t:mm:ss (som på strekklappen)."""
    if sek is None:
        return ""
    neg = sek < 0
    s = abs(int(sek))
    t, rest = divmod(s, 3600)
    m, ss = divmod(rest, 60)
    tekst = f"{t}:{m:02d}:{ss:02d}" if t else f"{m}:{ss:02d}"
    return "-" + tekst if neg else tekst
