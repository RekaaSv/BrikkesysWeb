"""Tester oppdateringsskriptet uten nett: zip-filer lages i minnet."""
import io
import zipfile
from pathlib import Path

import pytest

import oppdater


def lag_zip(filer, topp="BrikkesysWeb-v1.0/"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for navn, innhold in filer.items():
            z.writestr(topp + navn, innhold)
    return buf.getvalue()


@pytest.fixture
def mappe(tmp_path, monkeypatch):
    monkeypatch.setattr(oppdater, "MAPPE", tmp_path.resolve())
    return tmp_path.resolve()


def test_overskriver_programfiler_men_beholder_innstillinger(mappe):
    (mappe / "app.py").write_text("gammel")
    (mappe / "brikkesysweb.cfg").write_text("passord=hemmelig")
    (mappe / ".secret").write_text("s")
    (mappe / ".venv").mkdir()
    (mappe / ".venv" / "x.py").write_text("venv")
    z = lag_zip({"app.py": "ny", "brikkesysweb.cfg": "fra-github", "brikkesysweb.cfg.example": "[mysql]",
                 ".secret": "x", ".venv/x.py": "x", "templates/liste.html": "<html>", "start_web.sh": "#!/bin/bash"})
    n = oppdater.installer(z)
    assert (mappe / "app.py").read_text() == "ny"
    assert (mappe / "brikkesysweb.cfg").read_text() == "passord=hemmelig"
    assert (mappe / ".secret").read_text() == "s"
    assert (mappe / ".venv" / "x.py").read_text() == "venv"
    assert (mappe / "brikkesysweb.cfg.example").exists() and (mappe / "templates" / "liste.html").exists()
    assert (mappe / "start_web.sh").stat().st_mode & 0o111           # kjørbar
    assert n == 4


def test_nekter_filer_utenfor_mappa(mappe):
    with pytest.raises(RuntimeError):
        oppdater.installer(lag_zip({"../ond.txt": "x"}))
    assert not (mappe.parent / "ond.txt").exists()


def test_gitignore_og_gitattributes_oppdateres_men_ikke_git(mappe):
    oppdater.installer(lag_zip({".gitignore": "*.cfg", ".gitattributes": "*.sh eol=lf", ".git/config": "x"}))
    assert (mappe / ".gitignore").exists() and (mappe / ".gitattributes").exists() and not (mappe / ".git").exists()


def test_main_hopper_over_git_mappe(mappe, monkeypatch, capsys):
    (mappe / ".git").mkdir()
    monkeypatch.setattr(oppdater, "hent", lambda *a, **k: pytest.fail("skal ikke laste ned"))
    assert oppdater.main() == 0 and "git-mappe" in capsys.readouterr().out


def test_main_samme_versjon_laster_ikke_ned(mappe, monkeypatch, capsys):
    (mappe / "VERSION").write_text("v1.0\n")
    monkeypatch.setattr(oppdater, "siste_utgivelse", lambda: ("v1.0", "url"))
    monkeypatch.setattr(oppdater, "hent", lambda *a, **k: pytest.fail("skal ikke laste ned"))
    assert oppdater.main() == 0 and "siste versjon" in capsys.readouterr().out


def test_main_ny_versjon_skriver_versjonsfil(mappe, monkeypatch):
    (mappe / "VERSION").write_text("v0.9\n")
    monkeypatch.setattr(oppdater, "siste_utgivelse", lambda: ("v1.0", "url"))
    monkeypatch.setattr(oppdater, "hent", lambda *a, **k: lag_zip({"app.py": "ny"}))
    assert oppdater.main() == 0
    assert (mappe / "VERSION").read_text().strip() == "v1.0" and (mappe / "app.py").read_text() == "ny"


def test_main_nettfeil_gir_kode_0_og_endrer_ingenting(mappe, monkeypatch, capsys):
    (mappe / "app.py").write_text("gammel")
    def feil(*a, **k):
        raise OSError("ingen nett")
    monkeypatch.setattr(oppdater, "siste_utgivelse", feil)
    assert oppdater.main() == 0
    assert (mappe / "app.py").read_text() == "gammel" and "Fortsetter" in capsys.readouterr().out


def test_main_uten_utgivelse_bruker_main_og_oppdaterer_alltid(mappe, monkeypatch):
    (mappe / "VERSION").write_text("main\n")
    monkeypatch.setattr(oppdater, "siste_utgivelse", lambda: ("main", "url"))
    monkeypatch.setattr(oppdater, "hent", lambda *a, **k: lag_zip({"app.py": "nyeste"}))
    oppdater.main()
    assert (mappe / "app.py").read_text() == "nyeste"


def test_fjerner_utdaterte_filer(mappe):
    (mappe / "README.txt").write_text("gammel")
    oppdater.installer(lag_zip({"README.md": "ny"}))
    assert not (mappe / "README.txt").exists() and (mappe / "README.md").exists()
