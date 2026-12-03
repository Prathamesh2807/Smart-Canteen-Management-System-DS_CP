@echo off
echo =======================================================
echo Compiling Smart Canteen Management System with MySQL...
echo =======================================================

g++ -std=c++11 main.cpp data_structures/MenuLinkedList.cpp data_structures/OrderQueue.cpp data_structures/PriorityOrder.cpp data_structures/FoodHashTable.cpp database/Database.cpp -o main.exe

if %ERRORLEVEL% equ 0 (
    echo [Build Successful] Running main.exe...
    echo.
    main.exe
) else (
    echo [Build Failed] Please check compilation errors.
)
