@echo off
cd /d "%~dp0.."
py -3 observer\bootstrap.py %*
exit /b %errorlevel%
