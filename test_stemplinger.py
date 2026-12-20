from stemplinger import (skill_avlesing, flett, parse_loype, parse_stemplinger, sek_paa_dagen, tidsjustering, tidtekst)
from datetime import datetime, timedelta


def rader(l, s, j=0):
    return [(r["post"], r["kode"], tidtekst(r["tid"]), r["type"]) for r in flett(parse_loype(l), parse_stemplinger(s), j)]


def test_eksempel_fra_strekklappen():
    # Fasit: 'Strekkdetaljer' i Brikkesys strekklapp.pdf
    ut = rader("122 121 120 125 140 143 126",
               "122 424, 121 538, 132 552, 120 615, 140 972, 144 1034, 126 1323")
    assert ut == [(1, "122", "7:04", "ok"), (2, "121", "8:58", "ok"), (None, "132", "9:12", "ekstra"),
                  (3, "120", "10:15", "ok"), (4, "125", "", "mangler"), (5, "140", "16:12", "ok"),
                  (None, "144", "17:14", "ekstra"), (6, "143", "", "mangler"), (7, "126", "22:03", "ok")]


def test_poster_etter_siste_stempling_mangler():
    ut = rader("1 2 3", "1 10 2 20")
    assert ut[-1] == (3, "3", "", "mangler")


def test_ingen_stemplinger_og_ingen_loype():
    assert [r[3] for r in rader("1 2", "")] == ["mangler", "mangler"]
    assert rader("", "5 10") == [(None, "5", "0:10", "ekstra")]


def test_samme_post_to_ganger_i_loypa():
    ut = rader("100 101 100 102", "100 10 101 20 100 30 102 40")
    assert [(r[0], r[1]) for r in ut] == [(1, "100"), (2, "101"), (3, "100"), (4, "102")]
    assert all(r[3] == "ok" for r in ut)


def test_utenfor_rekkefolge():
    ut = rader("1 2 3", "2 10 1 20 3 30")
    assert ut == [(1, "1", "", "mangler"), (2, "2", "0:10", "ok"), (None, "1", "0:20", "ekstra"), (3, "3", "0:30", "ok")]


def test_justering_og_parsing():
    assert rader("1", "1 400", -300) == [(1, "1", "1:40", "ok")]
    assert parse_stemplinger("1 10 2") == [("1", 10)]                 # overskytende verdi ignoreres
    assert parse_stemplinger("1 x") == [("1", "x")]                    # ikke tolkbar tid beholdes som tekst
    assert parse_stemplinger(None) == [] and parse_loype(None) == []
    assert tidsjustering("B", 100, 400) == (0, None)
    assert tidsjustering("S", 61500, 61800) == (-300, None)
    assert tidsjustering(None, None, 61800)[0] == 0 and tidsjustering(None, None, 61800)[1]
    assert sek_paa_dagen(datetime(2026, 6, 11, 17, 15, 30)) == 17 * 3600 + 15 * 60 + 30
    assert sek_paa_dagen(timedelta(hours=1)) == 3600 and sek_paa_dagen(None) is None
    assert tidtekst(3661) == "1:01:01" and tidtekst(7) == "0:07" and tidtekst(None) == ""


def test_maalpost_er_siste_kode_uansett_kode():
    f = flett(parse_loype("122 121 161"), parse_stemplinger("122 10 121 20"))
    assert [(r["post"], r["maal"], r["type"]) for r in f] == [(1, False, "ok"), (2, False, "ok"), (3, True, "mangler")]
    f = flett(parse_loype("5 6 99"), parse_stemplinger("5 1 6 2 99 3"))
    assert [r["maal"] for r in f] == [False, False, True]
    f = flett(parse_loype("1 2"), parse_stemplinger("3 5"))          # ingen treff: ekstra først, så løypa uten tid
    assert [(r["type"], r["maal"]) for r in f] == [("ekstra", False), ("mangler", False), ("mangler", True)]


def test_avlesingsstempling_skilles_ut():
    loype = parse_loype("122 121 161")
    s, a = skill_avlesing(parse_stemplinger("122 10 121 20 161 90 250 100"), loype)
    assert a == ("250", 100) and s[-1] == ("161", 90)
    s, a = skill_avlesing(parse_stemplinger("122 10 252 100"), loype)
    assert a == ("252", 100)
    s, a = skill_avlesing(parse_stemplinger("122 10 161 90"), loype)          # ingen avlesing
    assert a is None and len(s) == 2
    s, a = skill_avlesing(parse_stemplinger("122 10 250 100 161 90"), loype)   # 250 midt i listen er ikke avlesing
    assert a is None and len(s) == 3
    s, a = skill_avlesing([], loype)
    assert a is None and s == []


def test_desimaltall_og_ukjent_tidsformat():
    assert parse_stemplinger("122 424.7, 121 538, 120 39") == [("122", 424), ("121", 538), ("120", 39)]
    f = flett(parse_loype("1 2"), parse_stemplinger("1 12:34 2 20"))
    assert f[0]["tid"] is None and f[0]["raa"] == "12:34" and f[1]["tid"] == 20


def test_komma_mellom_grupper_og_blank_mellom_kode_og_tid():
    assert parse_stemplinger("122 424, 121 538, 250 2500") == [("122", 424), ("121", 538), ("250", 2500)]
    assert parse_stemplinger("122 424,121 538") == [("122", 424), ("121", 538)]
    assert parse_stemplinger("122 424 121 538") == [("122", 424), ("121", 538)]   # også uten komma
