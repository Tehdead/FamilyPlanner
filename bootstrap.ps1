<# FamilyPlanner Bootstrap - Aurion & Tehdead
   Sets up virtual environment, installs deps, seeds data, and runs a test.
#>

$ErrorActionPreference = 'Stop'
function Info($m){Write-Host "[INFO] $m" -ForegroundColor Gray}
function Ok($m){Write-Host "[OK] $m" -ForegroundColor Green}
function Warn($m){Write-Host "[WARN] $m" -ForegroundColor Yellow}
function Fail($m){Write-Host "[ERR] $m" -ForegroundColor Red;exit 1}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
cd $root

# --- step 1: ensure venv -------------------------------------------------
if (-not (Test-Path ".\.venv\Scripts\python.exe")){
    Info "Creating virtual environment..."
    python -m venv .venv
if (-not (Test-Path ".\.venv\Scripts\python.exe")) { Fail "venv creation failed" }
}
Ok "Virtual environment ready."

# --- step 2: install deps ------------------------------------------------
.\.venv\Scripts\python.exe -m pip install --upgrade pip
@"
PyYAML
reportlab
python-docx
Pillow
rich
"@ | Out-File -Encoding utf8 requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Ok "Dependencies installed."

# --- step 3: folders -----------------------------------------------------
foreach($f in "data","data\weeks","data\recipes","themes","output","output\logs"){
    if(-not (Test-Path $f)){New-Item -ItemType Directory -Path $f|Out-Null}
}
Ok "Folder tree created."

# --- step 4: sample data -------------------------------------------------
$weekFile="data\weeks\2025-W45.yaml"
if(-not (Test-Path $weekFile)){
@"
week: 2025-W45
monday:
  main: honey_garlic_chicken
  dessert: chocolate_pudding
tuesday:
  main: chili
wednesday:
  main: sesame_chicken_rice
thursday:
  main: tacos
friday:
  main: stuffed_peppers
saturday:
  main: family_pizza_night
sunday:
  main: roast_beef
"@|Out-File -Encoding utf8 $weekFile
}
$recipe="data\recipes\honey_garlic_chicken.yaml"
if(-not (Test-Path $recipe)){
@"
id: honey_garlic_chicken
title: Honey Garlic Chicken (Slow Cooker)
serves: 6
ingredients:
  - qty: 2 lb
    item: chicken thighs
  - qty: 1/2 cup
    item: honey
  - qty: 1/3 cup
    item: soy sauce
steps:
  - Mix ingredients.
  - Slow cook 4–5 hrs.
"@|Out-File -Encoding utf8 $recipe
}
Ok "Sample data seeded."

# --- step 5: run quick test ---------------------------------------------
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force | Out-Null
Info "Running validation..."
.\.venv\Scripts\python.exe planner.py validate week 2025-W45
Info "Running generator..."
.\.venv\Scripts\python.exe planner.py generate week 2025-W45
Ok "Bootstrap complete. Logs in output\logs"
