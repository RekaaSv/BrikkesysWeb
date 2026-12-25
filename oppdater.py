"""Henter siste versjon av Brikkesys løpskontor fra GitHub og legger filene over denne mappa. Bruker bare standardbiblioteket.

Henter siste *utgivelse* (Releases). Finnes ingen utgivelse ennå, brukes siste kode på main.
Beholder alltid: .venv, *.cfg, .secret, .env, *.log (og alt som begynner med .git).
Gjør ingenting i en mappe som er et git-oppsett (utviklingsmappe): bruk git der.
Avslutter med kode 0 også ved nettfeil, så installasjonen kan fortsette med det som ligger her.
"""
import io
import json
import shutil
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

REPO = "RekaaSv/BrikkesysWeb"
MAPPE = Path(__file__).resolve().parent
BEHOLD_MAPPER = {".venv", "__pycache__", ".pytest_cache", ".idea"}
BEHOLD_FILER = {".secret", ".env"}
FJERN = ["README.txt"]                       # filer som er fjernet fra programmet og skal slettes hos brukerne
BEHOLD_ENDELSER = (".cfg", ".log")           # ikke *.cfg.example: den følger med oppdateringen


def hent(url, tidsavbrudd=30):
    foresp = urllib.request.Request(url, headers={"User-Agent": "brikkesysweb-oppdater"})
    with urllib.request.urlopen(foresp, timeout=tidsavbrudd) as svar:
        return svar.read()


def siste_utgivelse():
    """Returnerer (tag, zip-url). Uten utgivelse: ('main', url til main)."""
    try:
        data = json.loads(hent(f"https://api.github.com/repos/{REPO}/releases/latest"))
        tag = data["tag_name"]
        return tag, f"https://github.com/{REPO}/archive/refs/tags/{tag}.zip"
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    return "main", f"https://github.com/{REPO}/archive/refs/heads/main.zip"


def skal_beholdes(rel):
    """True hvis filen (relativ sti i pakken) ikke skal overskrives."""
    deler = rel.parts
    if any(d in BEHOLD_MAPPER or d.startswith(".git") and d != ".gitattributes" and d != ".gitignore" for d in deler[:-1]):
        return True
    navn = deler[-1]
    return navn in BEHOLD_FILER or navn.endswith(BEHOLD_ENDELSER)


def installer(zip_bytes):
    n = 0
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        toppmappe = {m.filename.split("/")[0] for m in z.infolist() if m.filename.strip("/")}
        if len(toppmappe) != 1:
            raise RuntimeError("Uventet innhold i zip-filen.")
        prefiks = toppmappe.pop() + "/"
        for m in z.infolist():
            if m.is_dir() or not m.filename.startswith(prefiks):
                continue
            rel = Path(m.filename[len(prefiks):])
            mal = (MAPPE / rel).resolve()
            if MAPPE not in mal.parents:                      # vern mot ../ i zip-filer
                raise RuntimeError(f"Ugyldig filsti i zip-filen: {m.filename}")
            if skal_beholdes(rel):
                continue
            mal.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as kilde, open(mal, "wb") as ut:
                shutil.copyfileobj(kilde, ut)
            if rel.suffix == ".sh":
                mal.chmod(mal.stat().st_mode | 0o111)
            n += 1
    for navn in FJERN:
        (MAPPE / navn).unlink(missing_ok=True)
    return n


def main():
    if (MAPPE / ".git").exists():
        print("Dette er en git-mappe (utvikling). Bruk git til å oppdatere; hopper over nedlasting.")
        return 0
    try:
        tag, url = siste_utgivelse()
        versjonsfil = MAPPE / "VERSION"
        na = versjonsfil.read_text().strip() if versjonsfil.exists() else ""
        if tag != "main" and tag == na:
            print(f"Du har allerede siste versjon ({tag}).")
            return 0
        print(f"Laster ned {tag} fra GitHub ...")
        n = installer(hent(url, 120))
        versjonsfil.write_text(tag + "\n")
        print(f"Oppdatert til {tag} ({n} filer). Innstillinger og passord er beholdt.")
    except Exception as e:                                    # noqa: BLE001
        print(f"OBS: Kunne ikke hente ny versjon ({e}). Fortsetter med det som ligger her.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
