@echo off
echo ========================================
echo   PriceOracle - Запуск парсера
echo ========================================
echo.
call venv\Scripts\activate
python scheduler.py
pause
