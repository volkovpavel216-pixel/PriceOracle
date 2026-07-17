@echo off
echo ========================================
echo   PriceOracle - Запуск веб-интерфейса
echo ========================================
echo.
call venv\Scripts\activate
python dashboard/flask_app.py
pause
