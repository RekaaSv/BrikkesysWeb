# Installerer eller oppdaterer Brikkesys web (Windows). Kjøres via install.bat (dobbeltklikk).
# Kjør samme igjen senere for å hente ny versjon.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
function Feil($m) { Write-Host "FEIL: $m" -ForegroundColor Red; exit 1 }

# 1. Hent siste versjon fra GitHub
if ((Test-Path ".git") -and (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Henter siste versjon fra GitHub ..."
    git pull --ff-only
    if ($LASTEXITCODE -ne 0) { Write-Host "OBS: Kunne ikke oppdatere fra GitHub (lokale endringer eller ingen nett). Fortsetter med det som ligger her." -ForegroundColor Yellow }
}

# 2. Python
$py = $null; $pyArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $py = "py"; $pyArgs = @("-3") }
elseif (Get-Command python -ErrorAction SilentlyContinue) { $py = "python" }
if (-not $py) { Feil "Python mangler. Installer fra https://www.python.org/downloads/ og huk av 'Add python.exe to PATH'." }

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

# 4. Konfigurasjon (spør bare første gang)
if (-not (Test-Path "brikkesysweb.cfg") -and -not $env:BRIKKESYS_CFG) {
    Write-Host ""
    Write-Host "Oppsett av databasen (Enter = foreslått verdi):"
    $h = Read-Host "  Server (host) [localhost]"; if (-not $h) { $h = "localhost" }
    $p = Read-Host "  Port [3306]"; if (-not $p) { $p = "3306" }
    $u = Read-Host "  Bruker [root]"; if (-not $u) { $u = "root" }
    $sec = Read-Host "  Passord" -AsSecureString
    $pw = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
    $d = Read-Host "  Database [resultatdatabase]"; if (-not $d) { $d = "resultatdatabase" }
    $tekst = "[mysql]`r`nhost = $h`r`nport = $p`r`nuser = $u`r`npassword = $pw`r`ndatabase = $d`r`n"
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot "brikkesysweb.cfg"), $tekst, (New-Object Text.UTF8Encoding($false)))
    Write-Host "Skrev brikkesysweb.cfg."
}

# 5. Test databasen
Write-Host ""
& $venvpy sjekk_db.py
if ($LASTEXITCODE -ne 0) { Write-Host "Rett opp i brikkesysweb.cfg (eller start MySQL) og kjør install.bat på nytt." -ForegroundColor Yellow }

$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "Ferdig. Start serveren ved å dobbeltklikke start_web.bat"
if (-not $ip) { $ip = "<server-ip>" }
Write-Host "Åpne deretter i nettleseren:  http://${ip}:5000"
Write-Host ""
Write-Host "Windows-brannmuren spør første gang serveren startes. Svar Ja for privat nettverk,"
Write-Host "eller åpne porten manuelt (kjør som administrator):"
Write-Host '  netsh advfirewall firewall add rule name="Brikkesys web" dir=in action=allow protocol=TCP localport=5000 profile=private'
