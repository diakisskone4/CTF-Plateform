@echo off
cd /d "%~dp0"
if exist .venv\pret goto lancer
echo Premiere utilisation : installation en cours...
python -m venv .venv || goto erreur
.venv\Scripts\python -m pip install -q -r requirements.txt || goto erreur
echo ok> .venv\pret
:lancer
if not exist data\flags.json .venv\Scripts\python installer.py || goto erreur
.venv\Scripts\python lancer.py %*
pause
exit /b
:erreur
echo Echec. Verifiez que Python 3.11 ou plus recent est installe.
pause
exit /b 1
