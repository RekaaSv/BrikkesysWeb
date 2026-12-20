#!/bin/bash
# Installerer eller oppdaterer Brikkesys løpskontor (Linux). Kjør fra mappa du har pakket ut:  bash install.sh
# Kjør samme kommando igjen senere for å hente ny versjon fra GitHub.
set -e
cd "$(dirname "$0")"
feil() { echo "FEIL: $*" >&2; exit 1; }

# 1. Python 3.9 eller nyere
PY=""
for k in python3 python; do
  if command -v "$k" >/dev/null && "$k" -c "import sys; sys.exit(sys.version_info < (3, 9))" 2>/dev/null; then PY=$k; break; fi
done
[ -n "$PY" ] || feil "Fant ikke Python 3.9 eller nyere.  Installer:  sudo apt install python3 python3-venv"
"$PY" -c "import venv, ensurepip" 2>/dev/null || feil "python3-venv mangler.  Installer:  sudo apt install python3-venv"

# 2. Hent siste versjon fra GitHub (laster ned zip; krever ikke git). Start skriptet på nytt, det kan ha blitt oppdatert.
if [ -z "$BW_ETTER_OPPDATERING" ]; then
  "$PY" oppdater.py
  BW_ETTER_OPPDATERING=1 exec bash "$0" "$@"
fi

# 3. Virtuelt miljø og pakker
[ -d .venv ] || { echo "Lager .venv ..."; "$PY" -m venv .venv; }
echo "Installerer pakker ..."
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
chmod +x start_web.sh

# 4. Konfigurasjon: lages bare første gang, fra brikkesysweb.cfg.example (standardverdier, tomt passord)
NY_CFG=""
if [ ! -f brikkesysweb.cfg ] && [ -z "$BRIKKESYS_CFG" ]; then
  cp brikkesysweb.cfg.example brikkesysweb.cfg
  chmod 600 brikkesysweb.cfg
  NY_CFG=1
fi

# 5. Test databasen (hopper over når cfg-filen nettopp er laget og ikke kan være fylt ut ennå)
echo
if [ -n "$NY_CFG" ]; then
  echo "Laget brikkesysweb.cfg med standardverdier."
  echo ">>> Åpne brikkesysweb.cfg og fyll inn server, bruker, passord og database før du starter."
  echo "    Test kontakten med databasen etterpå:  .venv/bin/python sjekk_db.py"
else
  .venv/bin/python sjekk_db.py || echo "Rett opp i brikkesysweb.cfg (eller start MySQL) og kjør  bash install.sh  på nytt."
fi

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo
echo "Ferdig. Start serveren med:  ./start_web.sh"
echo "Åpne deretter i nettleseren:  http://${IP:-<server-ip>}:5000"
