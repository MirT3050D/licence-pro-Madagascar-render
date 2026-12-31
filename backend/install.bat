@echo off
title Licence Pro Madagascar - Serveur
cd /d "%~dp0"

:: 1. Verifie si le .venv existe deja et est fonctionnel sur CE PC
if not exist ".venv\Scripts\python.exe" goto CREATE_VENV
.venv\Scripts\python.exe --version >nul 2>&1
if not errorlevel 1 goto RUN_APP

echo ============================================================
echo  L'environnement virtuel provient d'un autre PC.
echo  Recreation propre et automatique pour ce PC...
echo ============================================================
rmdir /s /q .venv

:CREATE_VENV
echo ============================================================
echo  Premiere initialisation : Creation de l'environnement...
echo ============================================================

:: Detection de Python
set "PY_CMD="
python --version >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"

if "%PY_CMD%"=="" (
    py -3 --version >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py -3"
)

if "%PY_CMD%"=="" (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
        if exist "%%D\python.exe" set "PY_CMD=%%D\python.exe"
    )
)

if "%PY_CMD%"=="" (
    echo [ERREUR] Python est introuvable sur cette machine.
    echo Veuillez installer Python depuis https://www.python.org/
    echo Assurez-vous de bien cocher "Add Python to PATH" lors de l'installation.
    pause
    exit /b 1
)

echo Creation de l'environnement virtuel (.venv)...
%PY_CMD% -m venv .venv
if not exist ".venv\Scripts\python.exe" (
    echo [ERREUR] Impossible de creer le dossier .venv.
    pause
    exit /b 1
)

echo Installation des dependances...
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
echo Configuration terminee avec succes !
echo.

:RUN_APP
:: 2. Synchronisation automatique des donnees avec le serveur distant
echo Synchronisation des donnees en ligne...
.venv\Scripts\python.exe manage.py sync_db --pull

:: 3. Lancement du serveur
echo Lancement du serveur Django...
start "" "http://localhost:8000"
.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
