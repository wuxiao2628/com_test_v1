@echo off
echo 启动串口调试软件...
cd /d "%~dp0"
python serial_debugger.py
pause