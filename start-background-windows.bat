@echo off
rem Compatibility launcher: opens the desktop companion, never a service.
cd /d "%~dp0"
start "Adreplacer" ".venv\Scripts\pythonw.exe" -m adreplacer.app %*
