@echo off
chcp 65001

setlocal enabledelayedexpansion

set SCRIPT_DIR=%~dp0
set BACKEND_DIR=%SCRIPT_DIR%backend

title Kocaeli Haber Haritasi API

cls
echo ========================================
echo   Kocaeli Haber Haritasi Baslatiliyor
echo ========================================
echo.
echo API Sunucusu: http://localhost:5000
echo.

cd /d "%BACKEND_DIR%"

echo Bagimliliklari kontrol ediliyor...
py -3.11 -c "import flask; print('Flask OK')" 2>nul
if errorlevel 1 (
    echo HATA: Python 3.11 veya Flask bulunamadi!
    echo Lutfen "py -3.11 -m pip install -r ../requirements.txt" calistirin.
    pause
    exit /b 1
)

echo.
echo API baslatiliyor...
echo Kapatmak icin bu pencereyi kapatin veya CTRL+C basin.
echo.

REM API'yi arka planda baslat
start /b py -3.11 api.py

REM API hazir olana kadar bekle (max 30 saniye)
echo API yukleniyor (model yuklenmesi biraz zaman alabilir)...
set /a count=0
:waitloop
timeout /t 2 /nobreak >nul
set /a count+=1
py -3.11 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/stats')" 2>nul
if not errorlevel 1 (
    echo.
    echo API hazir! Tarayici aciliyor...
    start http://localhost:5000
    goto :running
)
if %count% lss 15 goto waitloop
echo.
echo UYARI: API baslatilamadi, yine de tarayici aciliyor...
start http://localhost:5000

:running
echo.
echo ========================================
echo   API Calisiyor - http://localhost:5000
echo ========================================
echo.

REM API kapanmasin diye bekle
py -3.11 -c "import time; time.sleep(999999)"

