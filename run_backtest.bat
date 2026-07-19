@echo off
where python >nul 2>&1
if %errorlevel%==0 (
  python backtest.py
) else (
  py -3 backtest.py
)
pause
