@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "APP_DIR=%~dp0"
set "APP_HOST=127.0.0.1"
set "APP_PORT=8010"
set "APP_URL=http://127.0.0.1:%APP_PORT%"
set "APP_ALLOWED_HOSTS="
set "APP_ALLOWED_ORIGINS="
set "EXPOSE_LAN=%EXPOSE_LAN%"
set "RUNTIME_EXE=%APP_DIR%SistemaFinanceiro\SistemaFinanceiro.exe"
set "SISTEMA_FINANCEIRO_DATA_DIR=%APP_DIR%data"

if not exist "%RUNTIME_EXE%" (
  echo Executavel do Sistema Financeiro nao encontrado.
  echo.
  echo Esperado em:
  echo %RUNTIME_EXE%
  echo.
  pause
  exit /b 1
)

:: If EXPOSE_LAN is set, detect an active IPv4 and expose the app.
if /I "!EXPOSE_LAN!"=="1" (
  for /f "usebackq tokens=*" %%i in (`powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object { $_.NetAdapter.Status -eq 'Up' -and $_.IPv4DefaultGateway -and $_.IPv4Address } | Select-Object -First 1 -ExpandProperty IPv4Address | Select-Object -ExpandProperty IPAddress) 2>$null"`) do set "LOCAL_IP=%%i"
  if not defined LOCAL_IP (
    echo Nao foi possivel detectar um IPv4 ativo com gateway padrao.
    echo Conecte o Windows a uma rede e tente novamente.
    pause
    exit /b 1
  )
  set "APP_HOST=0.0.0.0"
  set "APP_URL=http://!LOCAL_IP!:!APP_PORT!"
  set "APP_ALLOWED_HOSTS=!LOCAL_IP!,!LOCAL_IP!:!APP_PORT!"
  set "APP_ALLOWED_ORIGINS=http://!LOCAL_IP!:!APP_PORT!"
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $response = Invoke-WebRequest -UseBasicParsing -Uri $env:APP_URL -TimeoutSec 1; if ($response.StatusCode -ge 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>nul
if not %errorlevel%==0 (
  if not exist "%APP_DIR%data" mkdir "%APP_DIR%data"
  start "Sistema Financeiro Servidor" /D "%APP_DIR%" /min cmd /c "set APP_HOST=!APP_HOST!&& set APP_PORT=!APP_PORT!&& set APP_URL=!APP_URL!&& set APP_ALLOWED_HOSTS=!APP_ALLOWED_HOSTS!&& set APP_ALLOWED_ORIGINS=!APP_ALLOWED_ORIGINS!&& set SISTEMA_FINANCEIRO_DATA_DIR=!SISTEMA_FINANCEIRO_DATA_DIR!&& ""!RUNTIME_EXE!"" >> data\server.log 2>&1"

  for /l %%i in (1,1,40) do (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $response = Invoke-WebRequest -UseBasicParsing -Uri $env:APP_URL -TimeoutSec 1; if ($response.StatusCode -ge 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>nul
    if not errorlevel 1 goto open_app
    timeout /t 1 /nobreak >nul
  )
)

:open_app
start "" "%APP_URL%"
exit /b 0
