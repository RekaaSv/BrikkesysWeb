#!/bin/bash
# Starter Brikkesys løpskontor på port 5000 (Linux). Bruker .venv hvis den finnes.
# Sett BRIKKESYS_CFG hvis cfg ikke ligger i denne mappa.
cd "$(dirname "$0")"
umask 077
export BRIKKESYS_SECRET="${BRIKKESYS_SECRET:-$(cat .secret 2>/dev/null || (head -c 32 /dev/urandom | base64 | tee .secret))}"
GUNICORN=gunicorn
[ -x .venv/bin/gunicorn ] && GUNICORN=.venv/bin/gunicorn
exec "$GUNICORN" -w 2 -b 0.0.0.0:5000 app:app
