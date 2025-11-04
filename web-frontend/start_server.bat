@echo off
echo Starting Job Scraper Frontend...
echo.
cd /d "%~dp0"
python manage.py runserver
pause
