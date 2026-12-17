Brikkesys web (fase 2) - redigering av påmeldinger
Installasjon (Linux Mint):
  cd BrikkesysWeb
  python3 -m venv .venv && . .venv/bin/activate
  pip install -r requirements.txt
  cp brikkesysweb.cfg.example brikkesysweb.cfg   # fyll inn [mysql]; ev. BRIKKESYS_CFG=/annen/sti
  ./start_web.sh      # åpne http://<server-ip>:5000
Test: BRIKKESYS_CFG=<testbase-cfg> python -m pip install pytest && python -m pytest
Aldri kjør testene mot live-basen (de endrer rader).
Endringslogg: brikkesys_web_endringer.log (JSON-linjer). Ingen innlogging; kun lokalt nett.
MySQL-porten 3306 må ikke være nåbar fra Wifi.
