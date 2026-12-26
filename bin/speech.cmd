@echo off
rem speech.cmd: run the Speech app (apps\speech\main.ari), Transcribe and Speak, in a stock Ariadne
rem host, on Windows.
rem
rem   speech [--terminal] [--backend ftxui^|tvision] [--dry-run] [host flags...]
rem
rem As bin/speech does elsewhere: `arigl run` on the desktop, each component in its own window; in
rem the console, `ari run`. Never `arigl run --terminal`, as bin\earth.cmd does: that host has no
rem speech service. ari has, but no microphone, so in the console Transcribe takes recordings only.
rem The console is picked by --terminal or --backend, or in an SSH session.
rem
rem Other options go to the host before the document. The host gets no network unless one asks
rem for it: --net-allow ORIGIN lets Transcribe's Fetch reach ORIGIN (Fetch is hidden without it).
rem --no-saved-settings keeps the models and the voice picked out of the user's settings. With
rem CVC_SPEECH_FAKE=1 set, the host has libcvc's fake provider, for trying the app without an
rem engine (docs\speech.md).
rem
rem The documents are in <prefix>\share\ariadne-components, <prefix> being this script's
rem directory's parent, or at the root of a checkout. ari and arigl come from <prefix>\bin, else
rem PATH; SPEECH_ARI and SPEECH_ARIGL name others.
setlocal EnableExtensions DisableDelayedExpansion

set "ME=speech"
for %%I in ("%~dp0..") do set "PREFIX=%%~fI"
set "SHARE=%PREFIX%\share\ariadne-components"
if not exist "%SHARE%\apps\speech\main.ari" set "SHARE=%PREFIX%"
if exist "%SHARE%\apps\speech\main.ari" goto found
echo %ME%: the Speech app's documents are not in %PREFIX%\share\ariadne-components 1>&2
exit /b 2
:found

set "TERMINAL="
set "BACKEND="
set "DRYRUN="
set "HOSTARGS="

:parse
if "%~1"=="" goto parsed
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

rem The hosts: SPEECH_ARI / SPEECH_ARIGL, else <prefix>\bin, else PATH.
set "ARI=%SPEECH_ARI%"
if not defined ARI if exist "%PREFIX%\bin\ari.exe" set "ARI=%PREFIX%\bin\ari.exe"
if not defined ARI for %%X in (ari.exe) do set "ARI=%%~$PATH:X"
set "ARIGL=%SPEECH_ARIGL%"
if not defined ARIGL if exist "%PREFIX%\bin\arigl.exe" set "ARIGL=%PREFIX%\bin\arigl.exe"
if not defined ARIGL for %%X in (arigl.exe) do set "ARIGL=%%~$PATH:X"
if defined ARI goto have_host
if defined ARIGL goto have_host
echo %ME%: neither ari nor arigl is installed: looked in %PREFIX%\bin and on PATH (cvcpkg install arigl ari) 1>&2
exit /b 2
:have_host

rem arigl's window has the speech service, the microphone and the speakers. In the console only
rem ari has the service (arigl --terminal registers none), so the console is ari's.
if not defined TERMINAL goto desktop
if defined ARI (set "HOST=%ARI%" & goto host_ok)
echo %ME%: ari is not installed (looked in %PREFIX%\bin and on PATH; cvcpkg install ari), and arigl --terminal has no speech service 1>&2
exit /b 2
:desktop
if defined ARIGL (set "HOST=%ARIGL%" & goto host_ok)
echo %ME%: arigl is not installed; running in the console with ari (no microphone) 1>&2
set "HOST=%ARI%"
:host_ok

set CMDLINE="%HOST%" run
if /i "%BACKEND%"=="tvision" set CMDLINE=%CMDLINE% --backend tvision
set CMDLINE=%CMDLINE%%HOSTARGS% "%SHARE%\apps\speech\main.ari"

if not defined DRYRUN goto run
echo(%CMDLINE%
exit /b 0

:run
%CMDLINE%
exit /b %ERRORLEVEL%

:usage
echo usage: %ME% [--terminal] [--backend ftxui^|tvision] [--dry-run] [host flags...]
echo.
echo   --terminal       run in the console (ari) even on the desktop
echo   --backend NAME   the console backend: ftxui (default) or tvision; implies --terminal
echo   --dry-run        print the host command instead of running it
echo   -h, --help       this help
echo.
echo Other options go to the host (arigl or ari) before the document: --net-allow
echo ORIGIN lets Fetch reach ORIGIN (no network otherwise), --no-saved-settings
echo keeps the picks out of the user's settings. CVC_SPEECH_FAKE=1 in the
echo environment gives the host libcvc's fake provider (docs\speech.md).
exit /b 0
