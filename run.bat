@echo off
chcp 65001 > nul
set "PYTHON_EXE=C:\Users\maxdv\AppData\Local\Programs\Python\Python39\python.exe"
echo === EXAMPLE 1: SERVER CONFIG ===
"%PYTHON_EXE%" src/main.py -i example_server.txt
echo.
echo === EXAMPLE 2: GAME CONFIG ===
"%PYTHON_EXE%" src/main.py -i example_game.txt
echo.
echo === RUNNING UNIT TESTS ===
"%PYTHON_EXE%" -m unittest discover -s tests -v
pause