<#
Run one step against the hosted database. Run it yourself, in your own PowerShell
window, so the connection string never reaches a chat, a file or command history:

  powershell.exe -ExecutionPolicy Bypass -File scripts\online_catalogue.ps1 -Step load

  migrate  apply the Alembic migrations (owner role)
  load     preview, then load or update the public catalogue and its source list
  report   print the pipeline's data quality report

The output holds no connection details and is safe to paste.
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('migrate', 'load', 'report')]
    [string]$Step
)
$ErrorActionPreference = 'Stop'
$backend = Join-Path (Split-Path -Parent $PSScriptRoot) 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

# Every database command goes through the wrapper that hides the address.
function Invoke-Safely([string[]]$Arguments) {
    & $python -m deploy.safe_run @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Step failed: $($Arguments -join ' '). Nothing after it was run." }
}

function Confirm-Apply([string]$What) {
    return (Read-Host "Type apply to save $What, or press Enter to stop") -ceq 'apply'
}

$secure = Read-Host 'Paste the connection string (it stays hidden)' -AsSecureString
Push-Location $backend
try {
    $env:DATABASE_URL = [System.Net.NetworkCredential]::new('', $secure).Password
    switch ($Step) {
        'migrate' {
            Invoke-Safely 'alembic', 'upgrade', 'head'
            Invoke-Safely 'alembic', 'current'
        }
        'load' {
            Invoke-Safely 'deploy.load_catalogue'
            if (-not (Confirm-Apply 'these records')) { return }
            Invoke-Safely 'deploy.load_catalogue', '--apply'
            Invoke-Safely 'pipeline.sources', 'sync'
            if (Confirm-Apply 'this source list') { Invoke-Safely 'pipeline.sources', 'sync', '--apply' }
        }
        'report' {
            Invoke-Safely 'pipeline.report'
        }
    }
}
finally {
    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
    Pop-Location
}
