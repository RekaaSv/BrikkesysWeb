#!/bin/bash
# Starter Brikkesys web på port 5000. Sett BRIKKESYS_CFG hvis cfg ikke ligger i repo-roten.
cd "$(dirname "$0")"
export BRIKKESYS_SECRET="${BRIKKESYS_SECRET:-$(cat .secret 2>/dev/null || (head -c 32 /dev/urandom | base64 | tee .secret))}"
exec gunicorn -w 2 -b 0.0.0.0:5000 app:app
