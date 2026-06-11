@echo off
chcp 65001 > nul
setlocal

title Build Alteração de Data - Executável Final

echo ==========================================
echo 🚀 Build do executável - Alteração de Data
echo ==========================================

echo.
echo [1/3] Verificando Python...
py --version
if errorlevel 1 (
    echo ❌ Python não encontrado
    pause
    exit /b 1
)

echo.
echo [2/3] Limpando builds anteriores...

rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul

del "Alteração de Data.spec" 2>nul

REM =========================
REM CONFIGURA ÍCONE
REM =========================

set "ICON_OPTION="

if exist "icon.ico" (
    set "ICON_OPTION=--icon=icon.ico"
    echo ✅ Ícone personalizado ativado
)

echo.
echo [3/3] Compilando executável...

py -m PyInstaller ^
 --onedir ^
 --noconsole ^
 --name "Alteração de Data" ^
 %ICON_OPTION% ^
 --hidden-import=customtkinter ^
 --hidden-import=PIL ^
 --collect-all customtkinter ^
 --collect-all PIL ^
 main.py

echo.

REM =========================
REM VERIFICA RESULTADO
REM =========================

if exist "dist\Alteração de Data\Alteração de Data.exe" (

    echo ✅ SUCESSO!
    echo.
    echo 📍 Executável criado em:
    echo %CD%\dist\Alteração de Data\Alteração de Data.exe
    echo.
    echo 💡 Pode copiar a pasta inteira para qualquer PC Windows
    echo 💡 Não precisa Python instalado

) else (

    echo ❌ FALHA NA COMPILAÇÃO
    echo.
    echo Verifique os erros acima.

)

pause