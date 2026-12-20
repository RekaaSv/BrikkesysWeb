# Installerer eller oppdaterer Brikkesys løpskontor (Windows). Kjøres via install.bat (dobbeltklikk).
# Kjør samme igjen senere for å hente ny versjon fra GitHub.
param([switch]$EtterOppdatering)
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
function Feil($m) { Write-Host "FEIL: $m" -ForegroundColor Red; exit 1 }

# 1. Python 3.9 eller nyere
$py = $null; $pyArgs = @()
$kandidater = @(@{k="py"; a=@("-3")}, @{k="python"; a=@()})
foreach ($c in $kandidater) {
    if (Get-Command $c.k -ErrorAction SilentlyContinue) {
        & $c.k @($c.a) -c "import sys; sys.exit(1 if sys.version_info < (3, 9) else 0)" 2>$null
        if ($LASTEXITCODE -eq 0) { $py = $c.k; $pyArgs = $c.a; break }
    }
}
if (-not $py) { Feil "Fant ikke Python 3.9 eller nyere. Installer fra https://www.python.org/downloads/ og huk av 'Add python.exe to PATH'." }

# 2. Hent siste versjon fra GitHub (laster ned zip; krever ikke git). Start skriptet på nytt, det kan ha blitt oppdatert.
if (-not $EtterOppdatering) {
    & $py @pyArgs oppdater.py
    & powershell -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath -EtterOppdatering
    exit $LASTEXITCODE
}

# 3. Virtuelt miljø og pakker
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Lager .venv ..."
    & $py @pyArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { Feil "Kunne ikke lage virtuelt miljø." }
}
$venvpy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
Write-Host "Installerer pakker ..."
& $venvpy -m pip install -q --upgrade pip
& $venvpy -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Feil "Pakkeinstallasjonen feilet (sjekk nettforbindelsen)." }

# 4. Konfigurasjon: lages bare første gang, fra brikkesysweb.cfg.example (standardverdier, tomt passord)
$nyCfg = $false
if (-not (Test-Path "brikkesysweb.cfg") -and -not $env:BRIKKESYS_CFG) {
    Copy-Item "brikkesysweb.cfg.example" "brikkesysweb.cfg"
    $nyCfg = $true
}

# 5. Test databasen (hopper over når cfg-filen nettopp er laget og ikke kan være fylt ut ennå)
Write-Host ""
if ($nyCfg) {
    Write-Host "Laget brikkesysweb.cfg med standardverdier."
    Write-Host ">>> Åpne brikkesysweb.cfg (Notisblokk) og fyll inn server, bruker, passord og database før du starter." -ForegroundColor Yellow
    Write-Host "    Test kontakten med databasen etterpå:  .venv\Scripts\python.exe sjekk_db.py"
} else {
    & $venvpy sjekk_db.py
    if ($LASTEXITCODE -ne 0) { Write-Host "Rett opp i brikkesysweb.cfg (eller start MySQL) og kjør install.bat på nytt." -ForegroundColor Yellow }
}

$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "Ferdig. Start serveren ved å dobbeltklikke start_web.bat (etter at brikkesysweb.cfg er fylt ut)"
if (-not $ip) { $ip = "<server-ip>" }
Write-Host "Åpne deretter i nettleseren:  http://${ip}:5000"
Write-Host ""
Write-Host "Windows-brannmuren spør første gang serveren startes. Svar Ja for privat nettverk,"
Write-Host "eller åpne porten manuelt (kjør som administrator):"
Write-Host '  netsh advfirewall firewall add rule name="Brikkesys løpskontor" dir=in action=allow protocol=TCP localport=5000 profile=private'
