<#
.SYNOPSIS
  Restores a custom-format PostgreSQL backup created by backup_db.ps1.
  Use -VerifyOnly to inspect the archive table of contents without modifying the database.
#>
param(
  [Parameter(Mandatory = $true)][string]$DumpFile,
  [string]$EnvFile = "$PSScriptRoot\..\backend\.env",
  [string]$TargetDb = "",
  [switch]$VerifyOnly
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $DumpFile)) {
  throw "Dump file not found: $DumpFile"
}

$PgRestore = (Get-Command pg_restore -ErrorAction SilentlyContinue).Source
if (-not $PgRestore) {
  $candidates = @(
    "D:\stuffbyyosen\PostgreSQL\bin\pg_restore.exe",
    "C:\Program Files\PostgreSQL\19\bin\pg_restore.exe",
    "C:\Program Files\PostgreSQL\18\bin\pg_restore.exe",
    "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe",
    "C:\Program Files\PostgreSQL\16\bin\pg_restore.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { $PgRestore = $c; break }
  }
}
if (-not $PgRestore) {
  throw "pg_restore.exe not found in PATH or standard PostgreSQL directories."
}

if ($VerifyOnly) {
  $toc = & $PgRestore --list $DumpFile
  if ($LASTEXITCODE -ne 0) { throw "pg_restore --list failed (code $LASTEXITCODE)." }
  $tables = ($toc | Where-Object { $_ -match "TABLE public " }).Count
  Write-Host "Archive verified cleanly: $DumpFile ($tables public table entries)." -ForegroundColor Green
  exit 0
}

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

$DbName = if ($TargetDb) { $TargetDb } elseif ($envMap["DB_NAME"]) { $envMap["DB_NAME"] } else { "campus_qa" }
$DbUser = if ($envMap["DB_USER"]) { $envMap["DB_USER"] } else { "postgres" }
$DbHost = if ($envMap["DB_HOST"]) { $envMap["DB_HOST"] } else { "127.0.0.1" }
$DbPort = if ($envMap["DB_PORT"]) { $envMap["DB_PORT"] } else { "5432" }
$DbPass = $envMap["DB_PASSWORD"]

$confirm = Read-Host "WARNING: This will overwrite tables in database '$DbName'. Type RESTORE to proceed"
if ($confirm -ne "RESTORE") {
  Write-Host "Restore cancelled." -ForegroundColor Yellow
  exit 0
}

$prevPass = $env:PGPASSWORD
try {
  if ($DbPass) { $env:PGPASSWORD = $DbPass }
  & $PgRestore -h $DbHost -p $DbPort -U $DbUser -d $DbName --clean --if-exists --no-owner $DumpFile
  if ($LASTEXITCODE -ne 0) {
    throw "pg_restore exited with code $LASTEXITCODE."
  }
  Write-Host "Restore completed into '$DbName'." -ForegroundColor Green
} finally {
  $env:PGPASSWORD = $prevPass
}
