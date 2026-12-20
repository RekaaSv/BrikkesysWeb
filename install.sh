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

# 4. Konfigurasjon (spør bare første gang)
if [ ! -f brikkesysweb.cfg ] && [ -z "$BRIKKESYS_CFG" ]; then
  echo
  echo "Oppsett av databasen (Enter = foreslått verdi):"
  read -r -p "  Server (host) [localhost]: " H;      H=${H:-localhost}
  read -r -p "  Port [3306]: " P;                    P=${P:-3306}
  read -r -p "  Bruker [root]: " U;                  U=${U:-root}
  read -r -s -p "  Passord: " PW; echo
  read -r -p "  Database [resultatdatabase]: " DB;   DB=${DB:-resultatdatabase}
  umask 077
  printf '[mysql]\nhost = %s\nport = %s\nuser = %s\npassword = %s\ndatabase = %s\n' "$H" "$P" "$U" "$PW" "$DB" > brikkesysweb.cfg
  echo "Skrev brikkesysweb.cfg (kun lesbar for deg)."
fi

# 5. Test databasen
echo
if .venv/bin/python sjekk_db.py; then :; else
  echo "Rett opp i brikkesysweb.cfg (eller start MySQL) og kjør  bash install.sh  på nytt."
fi

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo
echo "Ferdig. Start serveren med:  ./start_web.sh"
echo "Åpne deretter i nettleseren:  http://${IP:-<server-ip>}:5000"
