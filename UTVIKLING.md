# Utvikling

Informasjon for deg som vil endre eller bidra til Brikkesys løpskontor. Installasjon og bruk står i [README.md](README.md).

## Teknikk

- Python med Flask 3, Jinja2 og HTMX. Bootstrap-CSS og `htmx.min.js` ligger lokalt i `static/` (ingen CDN, det skal virke uten internett).
- Ren SQL med PyMySQL (ingen ORM), én databasekobling per forespørsel.
- Produksjon: gunicorn på Linux (`start_web.sh`), waitress på Windows (`start_web.bat`).

## Filoversikt

| Fil | Innhold |
|---|---|
| `app.py` | Flask-ruter, SQL og malene som vises |
| `db.py` | Databasetilgang og lesing av `brikkesysweb.cfg` |
| `regler.py` | Hvilke felt som kan endres for hvilken status |
| `stemplinger.py` | Ren logikk for stemplinger og løypa (ingen database) |
| `templates/`, `static/` | Jinja-maler, lokal Bootstrap og HTMX |
| `install.sh`, `install.ps1`, `install.bat` | Installasjon og oppdatering |
| `oppdater.py` | Laster ned siste utgivelse fra GitHub (bare standardbiblioteket) |
| `sjekk_db.py` | Tester kontakten med databasen |
| `start_web.sh`, `start_web.bat` | Starter serveren |
| `tests/schema.sql`, `tests/data.sql` | Testbasen |

## Konfigurasjon

- `brikkesysweb.cfg` (seksjon `[mysql]`: host, port, user, password, database). Mal: `brikkesysweb.cfg.example`.
- Miljøvariabler: `BRIKKESYS_CFG` (annen cfg-fil), `BRIKKESYS_SECRET` (Flask-hemmelighet; `start_web` lager en i `.secret`),
  `BRIKKESYS_WEBLOG` (endringsloggen, standard `brikkesys_web_endringer.log`).
- Filene `*.cfg`, `.env`, `.secret`, `.venv/` og `*.log` skal **ikke** i git. Bare `*.cfg.example` skal med.

## Kjøre lokalt for utvikling

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

Kan kjøre utviklingsserveren mot en testbase, i stedet for løpsdatabasen. Eksempel (port 5055, slik `.vscode/launch.json` gjør):

```
BRIKKESYS_CFG=$PWD/brikkesysweb_test.cfg flask --app app run --debug --port 5055
```

Legger du `BRIKKESYS_CFG=...` i `.env`, bruker VS Code den automatisk. Last testbasen for hånd med `python tests/last_testbase.py`.

## Tester

- `test_regler.py`, `test_stemplinger.py` og `test_oppdater.py` trenger ikke database.
- `test_app.py` kjører mot en egen testbase og **sletter og laster tabellene på nytt før hver test**.

Oppsett av testbasen (én gang):

1. `mysql -u root -p -e "CREATE DATABASE resultatdatabase_test CHARACTER SET utf8mb3;"`
2. Lag `brikkesysweb_test.cfg` (som `brikkesysweb.cfg`, men `database = resultatdatabase_test`).
3. `export BRIKKESYS_CFG=$PWD/brikkesysweb_test.cfg` (eller legg linjen i `.env`)
4. `pip install pytest && python -m pytest`

Databasenavnet **må** ende på `_test`, ellers nekter testene å kjøre (sperre i `conftest.py` og `tests/last_testbase.py`).

## Viktige regler i koden

- **Optimistisk låsing på feltverdier.** `UPDATE names SET ... WHERE id=? AND <endrede felt> <=> gammel verdi`. Gamle verdier følger
  med i et signert skjult felt. Ingen treff (`rowcount == 0`) gir HTTP 409 og skjemaet lastes på nytt. Det er ingen periodisk
  oppfriskning av lista.
- **Statusregler** (`regler.py`): `R, A, D, Q, C` og `V` kan bare få endret navn, klubb og priselementer. `E, I, N, X, S, H, W, P` er åpne
  (navn, klubb, klasse, brikke, starttid, status, priselementer). Klasse kan aldri endres når `courceid` er satt (stafett/gaffel).
  Startnr kan ikke endres fra web.
- **Eventor-navn er låst.** Finnes rad i `eventor_personid` med `bid = names.id`, kan navnet ikke endres (sjekkes på serveren).
- **Telling.** Forventet = alle unntatt `N, X, V`. I mål = `A, D, E, R, Q, P`. Underveis = `H`. Mangler = Forventet − I mål.
- **Priselementer.** `names.invoicelevel` er en bitmaske mot `invoicelevels.bitmask` for løpet. Biter uten navn bevares ved lagring.
- **Norsk sortering og søk.** Basen bruker ofte `utf8mb3_general_ci`, der å = a. Appen pakker tekstkolonner i
  `CONVERT(... USING utf8mb4) COLLATE utf8mb4_nb_0900_ai_ci`. Finnes ikke den (MariaDB), brukes kolonnen uendret.
- **Resultater.** Rangering med `RANK()` på `status, time`. Utelater `N, X, V`. Stafett/lag (`teamno`) vises ikke. Statuslabeler ligger i
  `STATUS` i `app.py`, tabellen `status` brukes ikke.
- **Stemplinger.**
  - `names.codesandtimes` har komma mellom gruppene og blank mellom kode og sekunder, for eksempel `122 424, 121 538`.
  - Løypa hentes som i Brikkesys (`COALESCE` over løpers løype, klasse via `classcource` og klassen selv). `names.codes` brukes ikke.
  - Siste post i løypa er mål. En siste stempling med kode 250 eller høyere (ikke i løypa) er avlesing og vises ikke.
  - Er `timecalculation` ikke `B`, justeres tidene med `nulltime − starttime`.
- **Skriver aldri mot løpsdatabasen fra utvikling.** Verken tester, lasteskript eller utviklingsserver skal peke på en produksjonsbase.

## Utgivelser og oppdatering

Andre installasjoner henter oppdateringer fra siste **utgivelse** (Releases) på GitHub, ikke fra `main`.

1. Commit og push til `main`.
2. GitHub → Releases → *Create a new release* → ny tag (for eksempel `v0.1.1`) → *Publish release*.
   Ikke kryss av for pre-release, for da finner ikke `oppdater.py` utgivelsen.

`oppdater.py` skriver aldri over `*.cfg`, `.secret`, `.env`, `*.log` eller `.venv`, og gjør ingenting i en mappe som har `.git`.
Filer som er fjernet fra programmet, men som skal slettes hos brukerne, legges i listen `FJERN` i `oppdater.py`.

Skriptene `*.sh` må ha kjørerettighet i git: `git update-index --chmod=+x install.sh start_web.sh`.
`*.bat` og `*.ps1` lagres med CRLF (se `.gitattributes`). `install.ps1` har BOM, slik at norske tegn vises riktig i Windows PowerShell.


