# 五金供应链平台

打通上下游供应链的 B2B 管理平台。企业间像微信好友一样互加，通过后可互相查看库存并下单。支持 BOM 自动拆单、成交记录排位、通知推送、统计看板。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI (Python 3.11+) |
| ORM | SQLAlchemy 2.0 (async) |
| 数据库 | SQLite (开发) / PostgreSQL (生产) |
| 前端框架 | Next.js 16 (App Router) |
| UI | Tailwind CSS 4 + 内联 SVG 图标 |
| 状态管理 | TanStack Query + Zustand |
| 图表 | Recharts |

## 快速启动

### 1. 后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 初始化数据库 + Demo 数据
PYTHONPATH=. python3 scripts/seed_demo.py

# 启动 API 服务 (http://localhost:8000)
PYTHONPATH=. python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. 前端

```bash
cd frontend

# 安装依赖
pnpm install

# 启动开发服务器 (http://localhost:3000)
pnpm dev
```

### 3. 一键启动

```bash
bash start.sh
```

## Demo 账号

| 用户名 | 密码 | 角色 | 企业 |
|--------|------|------|------|
| `boss_hua` | `123456` | 企业管理员 | 华南五金制造厂 |
| `mgr_hua` | `123456` | 生产经理 | 华南五金制造厂 |
| `boss_dong` | `123456` | 企业管理员 | 东方螺丝供应商 |
| `boss_bei` | `123456` | 企业管理员 | 北方钢材加工厂 |

## 功能模块

### 好友关系
- 企业间发送/接受/拒绝好友邀请
- 类似微信好友，通过后互见库存
- 支持精细化库存可见性控制

### 库存管理
- 产品 + SKU + 分类 + 规格
- 库存数量 + 安全库存 + 库位
- 好友库存查看（按可见性过滤）
- 自动计算库存状态（正常/低库存/缺货）

### 订单管理
- 向好友企业下单
- 订单状态机：待确认 → 已确认 → 已完成 / 已取消
- 完成时自动扣减库存
- 订单状态流转日志

### 通知系统
- 企业级通知接收人配置（老板/生产经理等）
- 站内消息 + WebSocket 实时推送
- 策略模式分发（预留企业微信/钉钉机器人通道）
- 未读消息计数 + 通知铃铛

### 成交记录
- 订单完成后自动生成成交记录
- 最新成交自动排位第一（rank_score = 时间戳）
- 支持手动置顶（最多 10 条）
- 置顶区 + 普通区分开展示

### BOM 分解引擎
- BOM 树：邻接表 + level 辅助字段
- 递归 CTE 查询多级子树
- 订单自动拆解：成品 → BOM 展开 → 零件需求 → 供应商分组 → 子订单
- 零件-供应商映射（优先级 + 配额比例）
- 缺料预警

### 价格管理
- 后台管理成本价和展示价
- 前端不展示价格
- 支持有效期管理

### 统计看板
- 成交统计（按时间段/客户/品类）
- 库存分析（周转率/缺料预警/库存价值）
- 订单状态分布
- 可视化图表（折线图/柱状图/饼图）

## 项目结构

```
workspace/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 配置
│   │   ├── database.py          # 数据库引擎
│   │   ├── models.py            # 15 张表 ORM 模型
│   │   ├── dependencies.py      # 依赖注入 (JWT/RBAC)
│   │   ├── ws_manager.py        # WebSocket 管理
│   │   ├── middleware.py         # CORS 等中间件
│   │   ├── exceptions.py        # 全局异常
│   │   ├── common/              # 公共工具
│   │   └── modules/
│   │       ├── tenants/         # 企业/租户
│   │       ├── users/           # 用户/认证/RBAC
│   │       ├── relationships/   # 好友关系
│   │       ├── inventory/       # 库存管理
│   │       ├── orders/          # 订单管理
│   │       ├── notifications/   # 通知系统
│   │       ├── deals/           # 成交记录
│   │       ├── bom/             # BOM 分解
│   │       ├── prices/          # 价格管理
│   │       └── stats/           # 统计看板
│   ├── scripts/
│   │   └── seed_demo.py         # Demo 数据
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/                 # Next.js 页面 (14 页)
│       ├── components/          # UI 组件
│       ├── providers/           # Auth/Query Provider
│       ├── services/            # API 服务层
│       ├── hooks/               # 自定义 Hooks
│       ├── lib/                 # 工具库
│       └── types/               # TypeScript 类型
└── start.sh                     # 一键启动
```

## API 文档

启动后端后访问:
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 扩展性

- **新通知通道**: 实现 `NotificationChannel` 接口 → 注册到 `ChannelRegistry`，零耦合
- **BOM 替代料**: 在 `bom_items` 增加 `alternative_product_id` 字段
- **异步任务**: 引入 Celery + Redis 处理通知/拆单
- **多租户升级**: 共享 DB → Schema-per-tenant → 独立 DB
- **生产数据库**: 修改 `DATABASE_URL` 为 PostgreSQL 连接串

## 数据库 (15 张表)

```
tenants → users → roles → role_permissions ← permissions
tenants ← relationships → tenants
tenants → products → inventory_items → inventory_visibilities
tenants → orders → order_items, order_status_logs
orders → deal_records
tenants → bom_nodes → bom_items (树状)
tenants → part_supplier_mappings
tenants → notification_configs → notification_records → in_app_messages
tenants → prices
```
