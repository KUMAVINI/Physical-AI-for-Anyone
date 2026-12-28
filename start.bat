@echo off
cd /d "%~dp0"
if exist "runtime\pythonw.exe" (
  start "" "runtime\pythonw.exe" -m g1
  exit /b
)
chcp 65001 >nul
echo runtime 폴더가 없습니다. GitHub의 Releases에서 ZIP을 받아 풀면 바로 켜집니다.
echo 소스로 직접 준비하는 방법은 README의 개발자용 부분에 있습니다.
pause
