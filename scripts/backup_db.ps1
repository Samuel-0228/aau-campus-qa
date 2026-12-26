<#
.SYNOPSIS
  Creates a custom-format compressed PostgreSQL backup of campus_qa (NFR-14).
  Reads connection details from backend\.env without echoing credentials.
#>
param(
  [string]$EnvFile = "$PSScriptRoot\..\backend\.env",
  [string]$OutDir = "$PSScriptRoot\..\backups",
  [int]$RetainDays = 14
)

$ErrorActionPreference = "Stop"

# Locate pg_dump.exe
$PgDump = (Get-Command pg_dump -ErrorAction SilentlyContinue).Source
if (-not $PgDump) {
  $candidates = @(
    "D:\stuffbyyosen\PostgreSQL\bin\pg_dump.exe",
    "C:\Program Files\PostgreSQL\19\bin\pg_dump.exe",
    "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe",
    "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe",
    "C:\Program Files\PostgreSQL\16\bin\pg_dump.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { $PgDump = $c; break }
  }
}
if (-not $PgDump) {
  throw "pg_dump.exe not found in PATH or standard PostgreSQL directories."
}

# Parse backend\.env safely (ignore comments/empty lines)
$envMap = @{}
if (Test-Path $EnvFile) {
  Get-Content $EnvFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
      $idx = $line.IndexOf("=")
      $k = $line.Substring(0, $idx).Trim()
      $v = $line.Substring($idx + 1).Trim().Trim('"').Trim("'")
      $envMap[$k] = $v
    }
  }
}

$DbName = if ($envMap["DB_NAME"]) { $envMap["DB_NAME"] } else { "campus_qa" }
$DbUser = if ($envMap["DB_USER"]) { $envMap["DB_USER"] } else { "postgres" }
$DbHost = if ($envMap["DB_HOST"]) { $envMap["DB_HOST"] } else { "127.0.0.1" }
$DbPort = if ($envMap["DB_PORT"]) { $envMap["DB_PORT"] } else { "5432" }
$DbPass = $envMap["DB_PASSWORD"]

New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$OutFile = Join-Path (Resolve-Path $OutDir) "${DbName}_${Stamp}.dump"

$prevPass = $env:PGPASSWORD
try {
  if ($DbPass) { $env:PGPASSWORD = $DbPass }
  & $PgDump -h $DbHost -p $DbPort -U $DbUser -F c -b -f $OutFile $DbName
  if ($LASTEXITCODE -ne 0) {
    throw "pg_dump exited with code $LASTEXITCODE."
  }
} finally {
  $env:PGPASSWORD = $prevPass
}

if (-not (Test-Path $OutFile) -or (Get-Item $OutFile).Length -eq 0) {
  throw "Backup archive is missing or empty: $OutFile"
}

$SizeKB = [math]::Round((Get-Item $OutFile).Length / 1KB, 1)
Write-Host "Backup created successfully: $OutFile ($SizeKB KB)" -ForegroundColor Green

# Prune backups older than $RetainDays
if ($RetainDays -gt 0) {
  $cutoff = (Get-Date).AddDays(-$RetainDays)
  Get-ChildItem $OutDir -Filter "${DbName}_*.dump" | Where-Object { $_.LastWriteTime -lt $cutoff } | ForEach-Object {
    Remove-Item $_.FullName -Force
    Write-Host "Pruned old backup: $($_.Name)"
  }
}
