@echo off
rem Double-click to install the Vikno tray app for this Windows user.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-tray.ps1" %*
pause
