Brikkesys web (fase 2) - redigering av påmeldinger
Installasjon fra GitHub (serveren)
  Linux (Mint/Ubuntu):
    sudo apt install git python3 python3-venv           (kun første gang)
    git clone https://github.com/RekaaSv/BrikkesysWeb.git
    cd BrikkesysWeb && bash install.sh                  (spør om database, lager .venv, tester kontakten)
    ./start_web.sh                                      (port 5000)
  Windows:
    Installer Git for Windows og Python 3 (huk av "Add python.exe to PATH").
    git clone https://github.com/RekaaSv/BrikkesysWeb.git
    Dobbeltklikk install.bat, deretter start_web.bat    (waitress i stedet for gunicorn)
    Brannmur: svar Ja for privat nettverk første gang, eller se kommandoen install.bat viser.
  Oppdatere senere: kjør install.sh / install.bat på nytt (git pull + pakker). brikkesysweb.cfg og .secret beholdes.
  Åpne http://<server-ip>:5000 fra de andre PC-ene. Ingen innlogging; kun lokalt nett.
  Ligger databasen på en annen maskin: oppgi dens adresse under oppsettet. MySQL må da tillate brukeren fra serverens adresse.
  Ingen cfg-fil i appmappa? Sett BRIKKESYS_CFG til full sti.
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
