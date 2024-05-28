@echo off
REM Windows batch file for Finance Ledger CLI

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0

REM Change to script directory
cd /d "%SCRIPT_DIR%"

REM Run the Python CLI with all arguments
python finance_ledger.py %*