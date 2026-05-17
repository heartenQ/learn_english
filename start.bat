@echo off
echo Starting English Learning App...
echo.
echo The app will open at http://127.0.0.1:8000
echo Press Ctrl+C to stop the server
echo.

pip install -r requirements.txt --quiet 2>nul
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause
