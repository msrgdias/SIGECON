@echo off
title Instalacao SIGECON
color 0A

echo ============================================================
echo         INSTALACAO DO SIGECON - DESCOMPACTAR
echo ============================================================
echo.

:: Criar pasta de destino
set DESTINO=%USERPROFILE%\Desktop\SIGECON

echo Criando pasta de instalacao...
if not exist "%DESTINO%" mkdir "%DESTINO%"

echo Copiando arquivos...
xcopy /E /I /Y "SIGECON_APP" "%DESTINO%"

echo.
echo ============================================================
echo INSTALACAO CONCLUIDA!
echo ============================================================
echo.
echo O sistema foi instalado em: %DESTINO%
echo.
echo Para iniciar, acesse a pasta e execute o arquivo "iniciar.bat"
echo.
pause
