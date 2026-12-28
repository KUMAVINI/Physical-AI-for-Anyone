@echo off
cd /d "%~dp0"
if exist "runtime\pythonw.exe" (
  start "" "runtime\pythonw.exe" -m robots
  exit /b
)
chcp 65001 >nul
echo https://github.com/KUMAVINI/Physical-AI-for-Anyone/releases
echo.
echo runtime 폴더가 없습니다. 위 주소에서 ZIP을 받아 풀면 바로 켜집니다.
echo 소스로 직접 준비하는 방법은 README.ko.md의 개발자용 부분에 있습니다.
echo.
echo The folder runtime is missing. The ZIP from the address above has everything and starts right away.
echo README.md says how to prepare it from the source.
echo.
echo 缺少 runtime 文件夹。从上面的地址下载 ZIP 并解压后即可启动。
echo 从源代码准备的方法请看 README.zh.md 的开发者部分。
pause
