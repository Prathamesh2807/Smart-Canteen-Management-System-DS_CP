@echo off
title Smart Canteen Management System
echo ===============================================================
echo     Smart Canteen Management System - Unified Launcher
echo ===============================================================

echo [1/2] Compiling C++ Backend & Data Structures...
cd /d "%~dp0\backend"
g++ -std=c++11 main.cpp data_structures/MenuLinkedList.cpp data_structures/OrderQueue.cpp data_structures/PriorityOrder.cpp data_structures/FoodHashTable.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp database/Database.cpp -o main.exe
if %ERRORLEVEL% neq 0 (
    echo [ERROR] C++ compilation failed!
    pause
    exit /b %ERRORLEVEL%
)
g++ -std=c++11 nav_cli.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp -o nav_cli.exe
if %ERRORLEVEL% neq 0 (
    echo [ERROR] C++ compilation failed!
    pause
    exit /b %ERRORLEVEL%
)
g++ -std=c++11 menu_heap_cli.cpp data_structures/MenuPriceHeap.cpp -o menu_heap_cli.exe

if %ERRORLEVEL% neq 0 (
    echo [ERROR] C++ compilation failed!
    pause
    exit /b %ERRORLEVEL%
)

echo [2/2] Launching Web Server & REST API in background...
start "Canteen Web Server" /min python server.py

echo.
echo ===============================================================
echo  Web UI Live at: http://localhost:8000
echo  Launching Interactive C++ Console Dashboard...
echo ===============================================================
echo.

main.exe

