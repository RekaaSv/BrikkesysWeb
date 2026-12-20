Brikkesys løpskontor - redigering av påmeldinger, resultater og stemplinger i nettleser
Installasjon (serveren) - krever bare Python 3.9 eller nyere, ikke git
  1. Last ned siste versjon: github.com/RekaaSv/BrikkesysWeb -> Releases -> "Source code (zip)". Pakk ut.
  2. Linux (Mint/Ubuntu):   sudo apt install python3 python3-venv      (kun første gang)
                            bash install.sh      (lager .venv og brikkesysweb.cfg med standardverdier)
                            Åpne brikkesysweb.cfg og fyll inn server/bruker/passord/database.
                            ./start_web.sh       (port 5000)
     Windows:               Installer Python 3 fra python.org (huk av "Add python.exe to PATH").
                            Dobbeltklikk install.bat. Åpne brikkesysweb.cfg og fyll inn server/bruker/passord/database.
                            Dobbeltklikk så start_web.bat   (waitress i stedet for gunicorn)
                            Brannmur: svar Ja for privat nettverk første gang, eller se kommandoen install.bat viser.
  3. Åpne http://<server-ip>:5000 fra de andre PC-ene. Ingen innlogging; kun lokalt nett.
  Oppdatere senere: kjør install.sh / install.bat på nytt. Da lastes siste utgivelse ned fra GitHub og legges over
  programfilene. brikkesysweb.cfg, .secret og .venv beholdes. Mangler nett, brukes det som ligger der.
  Ligger databasen på en annen maskin: oppgi dens adresse under oppsettet. MySQL må da tillate brukeren fra serverens adresse.
  Ingen cfg-fil i appmappa? Sett BRIKKESYS_CFG til full sti.
  Slutter .venv å virke (Python avinstallert/byttet)? Slett mappa .venv og kjør installasjonen på nytt.
  Utvikling (git-mappe): oppdater.py gjør ingenting der; bruk git.
Lage ny utgivelse (utvikler): GitHub -> Releases -> Draft a new release -> ny tag (f.eks. v0.1.0) -> Publish release.
Tester:
  test_regler.py                 - kjører uten database.
  test_app.py                    - kjører mot en egen testbase og SLETTER/ENDRER data i den.
Oppsett av testbase (én gang):
  1. mysql -u root -p -e "CREATE DATABASE resultatdatabase_test CHARACTER SET utf8mb3;"
  2. Lag brikkesysweb_test.cfg (som brikkesysweb.cfg, men database = resultatdatabase_test).
  3. export BRIKKESYS_CFG=$PWD/brikkesysweb_test.cfg   (eller legg linjen i .env for VS Code)
  4. pip install pytest && python -m pytest
Testdata (tests/schema.sql og tests/data.sql) lastes på nytt før hver test. Databasenavnet MÅ ende på _test,
ellers nekter testene å kjøre. Last testbasen for hånd (for å prøve appen): python tests/last_testbase.py
Endringslogg: brikkesys_web_endringer.log (JSON-linjer). Ingen innlogging; kun lokalt nett.
MySQL-porten 3306 må ikke være nåbar fra Wifi.
