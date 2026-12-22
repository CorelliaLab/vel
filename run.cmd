@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (set "PYTHON=python") else (set "PYTHON=py -3")
echo Running the Atlas test plan...
if exist results\atlas.html move /Y results\atlas.html results\previous-atlas.html >nul
%PYTHON% bench.py atlas --campaign --out results
if errorlevel 3 goto done
if exist results\atlas.html start "" "results\atlas.html"
:done
pause
