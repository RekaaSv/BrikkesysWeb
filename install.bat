@echo off
rem Installerer eller oppdaterer Brikkesys web. Dobbeltklikk, eller kjor fra ledetekst.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" & pause & exit /b
