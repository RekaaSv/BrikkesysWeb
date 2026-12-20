#!/bin/bash
# Installerer eller oppdaterer Brikkesys web (Linux). Kjør fra mappa du har klonet fra GitHub:
#   git clone https://github.com/RekaaSv/BrikkesysWeb.git && cd BrikkesysWeb && bash install.sh
# Kjør samme kommando igjen senere for å hente ny versjon.
set -e
cd "$(dirname "$0")"
feil() { echo "FEIL: $*" >&2; exit 1; }

# 1. Hent siste versjon fra GitHub, og start skriptet på nytt (det kan ha blitt oppdatert).
if [ -z "$BW_ETTER_PULL" ]; then
  if [ -d .git ] && command -v git >/dev/null; then
    echo "Henter siste versjon fra GitHub ..."
    git pull --ff-only || echo "OBS: Kunne ikke oppdatere fra GitHub (lokale endringer eller ingen nett). Fortsetter med det som ligger her."
  fi
  BW_ETTER_PULL=1 exec bash "$0" "$@"
fi

# 2. Krav
command -v python3 >/dev/null || feil "python3 mangler.  Installer:  sudo apt install python3 python3-venv"
python3 -c "import venv, ensurepip" 2>/dev/null || feil "python3-venv mangler.  Installer:  sudo apt install python3-venv"

# 3. Virtuelt miljø og pakker
[ -d .venv ] || { echo "Lager .venv ..."; python3 -m venv .venv; }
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
