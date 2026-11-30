@echo off
echo ============================================
echo   Building Days Apply as a standalone app
echo ============================================
echo.
echo This window will close on its own when done.
echo It only needs to run once. This step got bigger
echo than before (a real web-display engine is now
echo bundled in), so expect several minutes, not one --
echo depending on your connection, it can take a while.
echo.

pip install -r requirements.txt
if errorlevel 1 goto :try_python_m_pip
goto :after_requirements

:try_python_m_pip
echo pip.exe was blocked -- trying the same thing through python.exe instead...
python -m pip install -r requirements.txt
if errorlevel 1 goto :error

:after_requirements
python -m pip install pyinstaller
if errorlevel 1 goto :error

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

python -m PyInstaller --clean days_apply.spec
if errorlevel 1 goto :error

echo.
echo Packaging the result into one shareable file...
if exist dist\DaysApply.zip del /q dist\DaysApply.zip
powershell -NoProfile -Command "Compress-Archive -Path 'dist\DaysApply' -DestinationPath 'dist\DaysApply.zip' -Force"

echo.
echo ============================================
echo   Done. Two things now exist in "dist":
echo     - DaysApply\DaysApply.exe   (use this one yourself)
echo     - DaysApply.zip             (send this one to anyone else)
echo   Extract the zip once on the other computer, then just
echo   double-click the .exe inside it from then on.
echo ============================================
pause
exit /b 0

:error
echo.
echo Something went wrong above. Scroll up to see the error message.
pause
exit /b 1
