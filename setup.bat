@echo off
echo === MD Overlay Setup ===
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

echo [1/4] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo [2/4] Activating virtual environment...
call venv\Scripts\activate.bat

echo [3/4] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo [4/4] Fetching card database...
python -c "from data.cards.fetch_cards import build_card_database; from pathlib import Path; build_card_database(Path('data/cards'))"

echo.
echo === Setup Complete ===
echo.
echo Next steps:
echo   1. Run 'venv\Scripts\activate.bat' to activate the environment
echo   2. Run 'python main.py scrape' to collect replay data
echo   3. Run 'python main.py calibrate --save' to calibrate OCR zones
echo   4. Run 'python main.py overlay' to start the overlay
echo.
pause
