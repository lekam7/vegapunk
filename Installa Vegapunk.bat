@echo off
rem Doppio clic qui per installare Vegapunk. Avvia installa.ps1 dalla stessa cartella.
title Installazione di Vegapunk
if not exist "%~dp0installa.ps1" (
  echo.
  echo   Non trovo installa.ps1 accanto a questo file.
  echo   Estrai tutto lo ZIP: tasto destro sul file ZIP, "Estrai tutto",
  echo   poi fai doppio clic su "Installa Vegapunk" dentro la cartella estratta.
  echo.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0installa.ps1" %*
rem Se PowerShell non e' riuscito nemmeno a partire, la finestra resta aperta.
if %errorlevel% equ 1 pause
