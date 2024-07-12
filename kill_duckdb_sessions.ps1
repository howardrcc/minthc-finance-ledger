# Kill all DuckDB connections and Python sessions
Write-Host "Killing DuckDB and Python processes..." -ForegroundColor Yellow

# Kill all Python processes
$pythonProcesses = Get-Process python* -ErrorAction SilentlyContinue
if ($pythonProcesses) {
    Write-Host "Found $($pythonProcesses.Count) Python process(es)" -ForegroundColor Green
    $pythonProcesses | ForEach-Object {
        Write-Host "Killing Python process: $($_.ProcessName) (PID: $($_.Id))"
        Stop-Process -Id $_.Id -Force
    }
} else {
    Write-Host "No Python processes found" -ForegroundColor Gray
}

# Kill any DuckDB processes (if running standalone)
$duckdbProcesses = Get-Process duckdb* -ErrorAction SilentlyContinue
if ($duckdbProcesses) {
    Write-Host "Found $($duckdbProcesses.Count) DuckDB process(es)" -ForegroundColor Green
    $duckdbProcesses | ForEach-Object {
        Write-Host "Killing DuckDB process: $($_.ProcessName) (PID: $($_.Id))"
        Stop-Process -Id $_.Id -Force
    }
} else {
    Write-Host "No DuckDB processes found" -ForegroundColor Gray
}

# Kill Jupyter processes that might be using DuckDB
$jupyterProcesses = Get-Process jupyter* -ErrorAction SilentlyContinue
if ($jupyterProcesses) {
    Write-Host "Found $($jupyterProcesses.Count) Jupyter process(es)" -ForegroundColor Green
    $jupyterProcesses | ForEach-Object {
        Write-Host "Killing Jupyter process: $($_.ProcessName) (PID: $($_.Id))"
        Stop-Process -Id $_.Id -Force
    }
} else {
    Write-Host "No Jupyter processes found" -ForegroundColor Gray
}

Write-Host "Process cleanup complete!" -ForegroundColor Green