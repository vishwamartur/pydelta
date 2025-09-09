@echo off
echo Starting HFT Trading System Backend...
cd /d E:\py\backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause
