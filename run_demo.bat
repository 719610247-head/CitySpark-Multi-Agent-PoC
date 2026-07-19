@echo off
where python >nul 2>&1
if %errorlevel%==0 (
  python demo.py
) else (
  py -3 demo.py
)
pause
