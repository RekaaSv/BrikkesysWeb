Brikkesys web (fase 2) - redigering av påmeldinger
Installasjon (Linux Mint):
  cd BrikkesysWeb
  python3 -m venv .venv && . .venv/bin/activate
  pip install -r requirements.txt
  cp brikkesysweb.cfg.example brikkesysweb.cfg   # fyll inn [mysql]; ev. BRIKKESYS_CFG=/annen/sti
  ./start_web.sh      # åpne http://<server-ip>:5000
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
