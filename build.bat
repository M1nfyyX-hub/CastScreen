@echo off
chcp 65001 >nul
echo === CastScreen build ===

python -m pip install --upgrade pyinstaller pystray pillow

python make_icon.py

python -m PyInstaller --noconfirm --onedir --windowed --name CastScreen --clean ^
  --hidden-import=pystray --hidden-import=PIL --hidden-import=PIL.Image app.py

if errorlevel 1 goto :fail

xcopy /E /Y /I vendor "dist\CastScreen\vendor\" >nul
copy /Y castscreen.ico "dist\CastScreen\" >nul
copy /Y README.txt "dist\CastScreen\" >nul
copy /Y update_config.json "dist\CastScreen\" >nul

echo Done: dist\CastScreen\CastScreen.exe
goto :end

:fail
echo BUILD FAILED
:end
pause
