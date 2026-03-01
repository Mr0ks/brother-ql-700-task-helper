@echo off
title House Printer
cd /d "%~dp0"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LINK=%STARTUP%\House Printer (background).lnk"

:menu
echo.
echo  === House Printer ===
echo.
if exist "%LINK%" (echo  Startup:  Yes) else (echo  Startup:  No)
echo.
echo  1. Run House Printer ^(server + tunnel^)
echo  2. Add to startup ^(run at logon^)
echo  3. Remove from startup
echo  4. Setup permanent tunnel ^(fixed URL, one-time^)
echo  5. Exit
echo.
set /p choice="  Choice (1-5): "

if "%choice%"=="1" goto run
if "%choice%"=="2" goto add
if "%choice%"=="3" goto remove
if "%choice%"=="4" goto setup
if "%choice%"=="5" exit /b 0
goto menu

:run
echo.
python "%~dp0run-all.py"
pause
goto menu

:add
echo.
echo  Adding to startup...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%LINK%'); $s.TargetPath='pythonw'; $s.Arguments='\"%~dp0run-all.py\"'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
if exist "%LINK%" (echo  Done.) else (echo  Failed.)
pause
goto menu

:remove
echo.
if exist "%LINK%" (del "%LINK%" & echo  Removed from startup.) else (echo  Not in startup.)
pause
goto menu

:setup
echo.
python "%~dp0setup-permanent-tunnel.py"
pause
goto menu
