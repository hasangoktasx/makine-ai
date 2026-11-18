@echo off
rem Tasarim motorunu baslatir ve tarayicida acar. Kapatmak icin bu pencereyi kapatin.
cd /d "%~dp0"
start "" "http://127.0.0.1:8770/"
".venv\Scripts\python.exe" sunucu.py
pause
