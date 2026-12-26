@echo off
rem earth.cmd: run the earth app (apps\earth\main.ari) in a stock Ariadne host, on Windows.
rem
rem   earth [--terminal] [--backend ftxui^|tvision] [--shell] [--offline] [host flags...] [-- earth options...]
rem
rem As bin/earth does elsewhere: `arigl run` on the desktop, the globe as the main screen; in the
rem console, `arigl run --terminal` (the scene drawn behind the widgets) where arigl is
rem installed, else `ari run` (no GL: the globe pre-rendered for the hour). The console is
rem picked by --terminal or --backend, or in an SSH session. --shell runs libcvc's Ariadne shell
rem on apps\catalog.json instead, with the earth open in it. The host may reach NASA GIBS
rem (--net-allow https://gibs.earthdata.nasa.gov), for today's clouds, and the cvcpkg registry
rem (https://cvcpkg.org), for the relief tiers, and nothing else; --offline gives it no network, and
rem the earth draws the packaged days and the atlas alone, as when they can't be reached.
rem
rem Other options go to the host before the document; options after -- go to the globe
rem (`earth -- --framing sunrise`; `earth -- --help` lists them). The documents are in
rem <prefix>\share\ariadne-components, <prefix> being this script's directory's parent, or at the
rem root of a checkout. ari and arigl come from <prefix>\bin, else PATH; EARTH_ARI and
rem EARTH_ARIGL name others.
setlocal EnableExtensions DisableDelayedExpansion

set "ME=earth"
for %%I in ("%~dp0..") do set "PREFIX=%%~fI"
set "SHARE=%PREFIX%\share\ariadne-components"
if not exist "%SHARE%\apps\earth\main.ari" set "SHARE=%PREFIX%"
if not exist "%SHARE%\apps\earth\main.ari" (
  echo %ME%: the earth's documents are not in %PREFIX%\share\ariadne-components 1>&2
  exit /b 2
)

set "TERMINAL="
set "BACKEND="
set "WANTSHELL="
set "OFFLINE="
set "DRYRUN="
set "HOSTARGS="
set "DOCARGS="

:parse
if "%~1"=="" goto parsed
if "%~1"=="--" goto docargs
if /i "%~1"=="--backend" (
  set "BACKEND=%~2"
  shift
  shift
  goto parse
)
if /i "%~1"=="--terminal" (
  set "TERMINAL=1"
  shift
  goto parse
)
if /i "%~1"=="--shell" (
  set "WANTSHELL=1"
  shift
  goto parse
)
if /i "%~1"=="--offline" (
  set "OFFLINE=1"
  shift
  goto parse
)
if /i "%~1"=="--dry-run" (
  set "DRYRUN=1"
  shift
  goto parse
)
if /i "%~1"=="--help" goto usage
if /i "%~1"=="-h" goto usage
set HOSTARGS=%HOSTARGS% %1
shift
goto parse

:docargs
shift
if "%~1"=="" goto parsed
set DOCARGS=%DOCARGS% %1
goto docargs

:parsed
if not defined BACKEND goto backend_ok
if /i "%BACKEND%"=="ftxui" (set "TERMINAL=1" & goto backend_ok)
if /i "%BACKEND%"=="tvision" (set "TERMINAL=1" & goto backend_ok)
echo %ME%: --backend is ftxui or tvision, not '%BACKEND%' 1>&2
exit /b 2
:backend_ok

rem No desktop to open a window on in an SSH session.
if defined SSH_CONNECTION set "TERMINAL=1"
if defined SSH_CLIENT set "TERMINAL=1"

rem The hosts: EARTH_ARI / EARTH_ARIGL, else <prefix>\bin, else PATH.
set "ARI=%EARTH_ARI%"
if not defined ARI if exist "%PREFIX%\bin\ari.exe" set "ARI=%PREFIX%\bin\ari.exe"
if not defined ARI for %%X in (ari.exe) do set "ARI=%%~$PATH:X"
set "ARIGL=%EARTH_ARIGL%"
if not defined ARIGL if exist "%PREFIX%\bin\arigl.exe" set "ARIGL=%PREFIX%\bin\arigl.exe"
if not defined ARIGL for %%X in (arigl.exe) do set "ARIGL=%%~$PATH:X"
if not defined ARI if not defined ARIGL (
  echo %ME%: neither ari nor arigl is installed: looked in %PREFIX%\bin and on PATH ^(cvcpkg install arigl^) 1>&2
  exit /b 2
)

rem The globe is a scene, so arigl draws it wherever it can: on the desktop, or with --terminal.
rem Only without arigl does the console get ari's pre-rendered globe.
set "MODE="
if defined TERMINAL (
  if defined ARIGL (set "HOST=%ARIGL%" & set "MODE= --terminal") else (set "HOST=%ARI%")
) else (
  if defined ARIGL (set "HOST=%ARIGL%") else (
    echo %ME%: arigl is not installed; running in the console with ari 1>&2
    set "HOST=%ARI%"
  )
)

set CMDLINE="%HOST%" run%MODE%
if /i "%BACKEND%"=="tvision" set CMDLINE=%CMDLINE% --backend tvision
rem today's clouds and the relief tiers (components\earth_view.ari): GIBS and cvcpkg.org, no other
if not defined OFFLINE set CMDLINE=%CMDLINE% --net-allow https://gibs.earthdata.nasa.gov --net-allow https://cvcpkg.org
set CMDLINE=%CMDLINE%%HOSTARGS%
if defined WANTSHELL goto shell
set CMDLINE=%CMDLINE% "%SHARE%\apps\earth\main.ari"%DOCARGS%
goto run

:shell
rem libcvc's shell, beside the host; it opens the catalog's earth (components\earth_view.ari).
for %%H in ("%HOST%") do set "HOSTDIR=%%~dpH"
set "SHELLDOC=%HOSTDIR%..\share\libcvc\ariadne\components\shell.ari"
if not exist "%SHELLDOC%" set "SHELLDOC=cvc://components/shell.ari"
set CMDLINE=%CMDLINE% "%SHELLDOC%" --catalog "%SHARE%\apps\catalog.json" --open earth
if defined DOCARGS echo %ME%: the shell opens the earth with its defaults; ignoring the options after -- 1>&2

:run
if defined DRYRUN (
  echo(%CMDLINE%
  exit /b 0
)
%CMDLINE%
exit /b %ERRORLEVEL%

:usage
echo usage: %ME% [--terminal] [--backend ftxui^|tvision] [--shell] [--offline] [host flags...] [-- earth options...]
echo.
echo   --terminal       run in the console even on the desktop
echo   --backend NAME   the console backend: ftxui (default) or tvision; implies --terminal
echo   --shell          run the Ariadne shell on the catalog, with the earth open in it
echo   --offline        no network: the packaged clouds, not today's from NASA GIBS, and
echo                    no relief tiers from cvcpkg.org
echo   --dry-run        print the host command instead of running it
echo   -h, --help       this help
echo.
echo Other options go to the host (ari or arigl) before the document. Options after
echo -- go to the globe; `%ME% -- --help` lists them.
exit /b 0
