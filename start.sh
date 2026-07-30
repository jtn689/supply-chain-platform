#!/bin/bash
# 五金供应链平台 - 一键启动脚本
set -e

echo "========================================="
echo "   五金供应链平台 - 一键启动"
echo "========================================="
echo ""

# 启动后端
echo "🚀 启动后端 (端口 8000)..."
cd "$(dirname "$0")/backend"
PYTHONPATH=. python3 scripts/seed_demo.py
PYTHONPATH=. python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "   后端 PID: $BACKEND_PID"

# 启动前端
echo "🚀 启动前端 (端口 3000)..."
cd "$(dirname "$0")/frontend"
pnpm dev &
FRONTEND_PID=$!
echo "   前端 PID: $FRONTEND_PID"

echo ""
echo "========================================="
echo "   启动完成!"
echo "   前端: http://localhost:3000"
echo "   后端: http://localhost:8000"
echo "   API文档: http://localhost:8000/docs"
echo ""
echo "   Demo 账号:"
echo "   boss_hua / 123456  (华南老板)"
echo "   boss_dong / 123456  (东方老板)"
echo "   boss_bei / 123456  (北方老板)"
echo "========================================="
echo ""
echo "按 Ctrl+C 停止所有服务"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
