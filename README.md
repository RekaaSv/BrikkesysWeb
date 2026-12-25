# Brikkesys løpskontor

Nettleserløsning for løpskontoret i orienteringsløp, som arbeider mot Brikkesys sin MySQL-database. PC-ene på kontoret
kan samtidig:

- se og søke i deltakerlista for et løp, med sortering på flere kolonner
- redigere påmeldinger (navn, klubb, klasse, brikkenr, starttid, status og priselementer) og lage nye påmeldinger
- resultater med utskrift for utvalgte klasser (viser antall som mangler i mål per klasse)
- kontrollere stemplinger mot løypa (diskkontroll i rød sone)

Programmet kjører på én maskin (serveren). De andre PC-ene åpner det i nettleseren. Det trengs ingen installasjon på dem.

> **Sikkerhet.** Programmet har ingen innlogging og er laget for et lukket lokalt nett.

## Krav

- **Python 3.9 eller nyere** på serveren. Ingenting annet må installeres for hånd.
- **MySQL versjon 8** Brikkesys sin MySQL database må være oppgradert til minst versjon 8.0, ref: https://brikkesys.no/usermanual/installasjon/mysql80

## Utvikler/Support

Sveinung Rekaa, 906 53 811, sveinung@rekaa.name

## Installasjon

1. Gå til [Releases](https://github.com/RekaaSv/BrikkesysWeb/releases), last ned **Source code (zip)** for siste utgivelse. Pakk den ut der du vil ha den, f.eks. C:\.

2. Kjør installasjonen.

   **Linux (Mint/Ubuntu):**
   ```
   sudo apt install python3 python3-venv     # kun første gang
   bash install.sh
   ```

   **Windows:** Installer Python 3 fra [python.org](https://www.python.org/downloads/) og huk av for «Add python.exe to PATH».
   Dobbeltklikk deretter `install.bat`.

   Installasjonen lager et eget Python-miljø (`.venv`), installerer pakkene og lager `brikkesysweb.cfg` med standardverdier.

3. Åpne `brikkesysweb.cfg` i en tekstredigerer og fyll inn MySQL parametrene. Standardverdiene ligger der allerede, unntatt passordet.

   ```
   [mysql]
   host = localhost
   port = 3306
   user = root
   password =
   database = resultatdatabase
   ```

   Ligger databasen på en annen maskin, skriver du dens adresse under `host`.

4. Start serveren.

   - Linux: `./start_web.sh`
   - Windows: dobbeltklikk `start_web.bat`

5. Åpne `http://<serverens-ip>:5000` i nettleseren, på serveren selv eller fra de andre PC-ene. Installasjonen viser adressen.
   Serveren stoppes med Ctrl+C (Linux) eller ved å lukke vinduet (Windows).

Vil du teste at databaseoppsettet er riktig, kjører du `.venv/bin/python sjekk_db.py` (Windows: `.venv\Scripts\python.exe sjekk_db.py`).

## Oppdatere

Kjør `install.sh` / `install.bat` på nytt. Da lastes siste utgivelse ned fra GitHub og legges over programfilene.
`brikkesysweb.cfg`, `.secret` og `.venv` beholdes. Mangler nettforbindelsen, brukes det som allerede ligger der.
Start serveren på nytt etterpå.

## Feilsøking

| Problem | Løsning |
|---|---|
| «Address already in use» ved start | En gammel server kjører på port 5000. Linux: `pkill -f gunicorn`. Windows: lukk det gamle serververinduet. |
| «Ingen kontakt med databasen» | Sjekk `brikkesysweb.cfg` (adresse, bruker, passord) og at MySQL kjører. |
| Programmet virker ikke etter at Python er avinstallert eller byttet | Slett mappa `.venv` og kjør installasjonen på nytt. |
| Windows finner ikke Python | Installer fra python.org og huk av «Add python.exe to PATH». Appen «python» fra Microsoft Store holder ikke. |

Endringer som gjøres i løpskontoret logges i `brikkesys_web_endringer.log` (én JSON-linje per endring).

## Lisens

MIT, se [LICENSE](LICENSE). For utviklere: se [UTVIKLING.md](UTVIKLING.md).
