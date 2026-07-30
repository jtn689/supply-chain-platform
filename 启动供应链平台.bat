@echo off
title 五金供应链平台
echo ========================================
echo   五金供应链平台 - 启动中...
echo ========================================
echo.

echo [1/2] 启动后端服务 (端口 8000)...
start "后端-五金供应链" cmd /k "cd /d H:\supply-chain-platform\backend && py -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

echo [2/2] 启动前端服务 (端口 3000)...
start "前端-五金供应链" cmd /k "cd /d H:\supply-chain-platform\frontend && npm run dev"

echo.
echo ========================================
echo   启动完成! 浏览器打开:
echo   http://localhost:3000/auth/login
echo.
echo   Demo 账号: boss_hua / 123456
echo ========================================
echo.
timeout /t 3 >nul
start http://localhost:3000/auth/login
