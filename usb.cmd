@echo off
py -3 -B "%~dp0observer\control.py" %*
exit /b %errorlevel%
