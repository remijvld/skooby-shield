@echo off
setlocal enabledelayedexpansion
title Skooby Shield - Build
color 0B

echo ============================================================
echo   SKOOBY SHIELD - Construction du logiciel installable
echo ============================================================
echo.

REM ---------------------------------------------------------------
REM 1. Verification de Python
REM ---------------------------------------------------------------
where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe ou n'est pas dans le PATH.
    echo Telechargez-le ici : https://www.python.org/downloads/
    echo Important : cochez "Add python.exe to PATH" lors de l'installation.
    pause
    exit /b 1
)
echo [OK] Python detecte.
python --version

REM ---------------------------------------------------------------
REM 2. Environnement virtuel + dependances
REM ---------------------------------------------------------------
echo.
echo [1/4] Preparation de l'environnement...
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

echo Installation des dependances (peut prendre quelques minutes)...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation des dependances.
    pause
    exit /b 1
)
echo [OK] Dependances installees.

REM ---------------------------------------------------------------
REM 3. Build PyInstaller
REM ---------------------------------------------------------------
echo.
echo [2/4] Compilation de l'application avec PyInstaller...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
pyinstaller skooby_shield.spec --noconfirm
if errorlevel 1 (
    echo [ERREUR] La compilation PyInstaller a echoue.
    pause
    exit /b 1
)
echo [OK] Application compilee dans dist\SkoobyShield\

REM ---------------------------------------------------------------
REM 4. Recherche d'Inno Setup et compilation de l'installateur
REM ---------------------------------------------------------------
echo.
echo [3/4] Recherche d'Inno Setup (ISCC.exe)...

set ISCC=
for %%P in (
    "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
    "%ProgramFiles%\Inno Setup 6\ISCC.exe"
    "%ProgramFiles(x86)%\Inno Setup 5\ISCC.exe"
) do (
    if exist %%P (
        set "ISCC=%%~P"
    )
)

if "%ISCC%"=="" (
    echo.
    echo [ATTENTION] Inno Setup n'est pas installe.
    echo L'application est compilee dans dist\SkoobyShield\SkoobyShield.exe
    echo mais l'installateur Setup.exe n'a pas pu etre genere.
    echo.
    echo Pour generer l'installateur final :
    echo   1. Telechargez Inno Setup ^(gratuit^) : https://jrsoftware.org/isdl.php
    echo   2. Installez-le, puis relancez ce script build.bat
    echo.
    pause
    exit /b 0
)

echo [OK] Inno Setup trouve : %ISCC%
echo.
echo [4/4] Generation de l'installateur Windows...
"%ISCC%" installer\skooby_shield.iss
if errorlevel 1 (
    echo [ERREUR] La generation de l'installateur a echoue.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   TERMINE !
echo   Votre installateur se trouve dans : dist_installer\
echo   Fichier : SkoobyShield_Setup_1.0.0.exe
echo.
echo   Double-cliquez sur ce fichier pour installer Skooby Shield
echo   comme un vrai logiciel Windows (raccourcis, desinstallation
echo   propre via "Applications installees", etc.)
echo ============================================================
echo.
pause
