# TeamFlow

一个可直接二次开发的 **FastAPI + Vue 3** 全栈项目基础框架。内置 JWT 登录、项目、成员、任务看板与仪表盘，前后端分层清晰，开箱即可运行。

![TeamFlow 概览](docs/dashboard.png)

## 功能

- **账号体系**：注册、登录、刷新令牌、退出登录、个人资料，密码使用 Argon2 哈希。
- **项目协作**：项目 CRUD、颜色与截止日期、所有者 / 管理员 / 成员三级角色、成员邀请与移除。
- **任务看板**：待处理 / 进行中 / 已完成三列，支持优先级、负责人、截止日期、跨列移动与增删改。
- **跨项目视图**：我的任务、逾期与本周到期统计、最近项目进度。
- **前端体验**：Vue 3 + TypeScript + Pinia + Vue Router，响应式布局、骨架屏、空状态、Toast、表单校验。
- **工程化**：Alembic 迁移、pytest + httpx 接口测试、Vitest 单元测试、Ruff、Docker Compose。

| 登录 | 项目看板 |
| --- | --- |
| ![登录](docs/login.png) | ![项目看板](docs/kanban.png) |

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | FastAPI、Pydantic v2、SQLAlchemy 2.0（async）、Alembic、PyJWT、pwdlib/Argon2 |
| 数据库 | 开发默认 SQLite，生产可使用 PostgreSQL（asyncpg） |
| 前端 | Vue 3.5、TypeScript、Vite 7、Pinia、Vue Router、Tailwind CSS 4、Axios、Lucide |
| 测试 | pytest、pytest-asyncio、httpx、Vitest、@vue/test-utils |
| 部署 | Docker Compose、Nginx、PostgreSQL |

## 目录结构

```text
teamflow/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # auth / users / projects / tasks / dashboard 路由
│   │   ├── core/            # 配置、安全、异常、日志、中间件
│   │   ├── db/              # Base、异步引擎与会话
│   │   ├── models/          # User / Project / ProjectMember / Task
│   │   ├── schemas/         # Pydantic 请求与响应模型
│   │   ├── services/        # 项目权限与序列化等复用逻辑
│   │   ├── main.py          # 应用工厂
│   │   └── seed.py          # 演示数据
│   ├── alembic/             # 数据库迁移
│   ├── tests/               # 接口与权限测试
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios 实例与接口封装
│   │   ├── components/      # UI / 布局 / 业务组件
│   │   ├── layouts/         # 登录布局、工作台布局
│   │   ├── lib/             # 格式化、常量、错误处理
│   │   ├── router/          # 路由与登录守卫
│   │   ├── stores/          # Pinia: auth / toast
│   │   ├── types/           # 与后端 schema 对应的类型
│   │   └── views/           # 登录、注册、概览、项目、任务、设置
│   ├── nginx.conf
│   └── vite.config.ts
├── docker-compose.yml
└── README.md
```

## 快速开始

环境要求：**Python 3.11+**、**Node.js 20+**、**pnpm 9+**（本项目以 Python 3.14 / Node 24 / pnpm 11 验证）。

### 1. 启动后端

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env        # Windows 可用: copy .env.example .env
```

生成随机密钥并替换 `.env` 中的 `SECRET_KEY`：

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

初始化数据库、写入演示数据并启动：

```bash
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

- API：<http://127.0.0.1:8000>
- Swagger 文档：<http://127.0.0.1:8000/docs>

### 2. 启动前端

```bash
cd frontend
pnpm install
pnpm dev
```

打开 <http://127.0.0.1:5173>。

### 3. 演示账号

```text
邮箱：demo@teamflow.dev
密码：Demo123456
```

`python -m app.seed` 还会创建 `lin@teamflow.dev`、`chen@teamflow.dev`（同密码），方便测试成员邀请。

> 如果 5173 / 8000 端口已被其他项目占用，可以临时改端口：
>
> ```bash
> # 后端
> uvicorn app.main:app --reload --port 8010
> # 前端（PowerShell）
> $env:VITE_PORT="5174"; $env:VITE_API_PROXY_TARGET="http://127.0.0.1:8010"; pnpm dev
> ```

## 测试与质量检查

```bash
# 后端
cd backend
.venv/Scripts/ruff check app tests     # macOS/Linux: .venv/bin/ruff
.venv/Scripts/pytest                    # 8 个接口测试

# 前端
cd frontend
pnpm typecheck
pnpm test                               # 9 个单元测试
pnpm build
```

## API 一览

统一前缀 `/api/v1`，除注册、登录、刷新和健康检查外均需 `Authorization: Bearer <access_token>`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/auth/register` | 注册并登录（写入 refresh cookie） |
| POST | `/auth/login` | 邮箱密码登录 |
| POST | `/auth/refresh` | 用 httpOnly cookie 换取新 access token |
| POST | `/auth/logout` | 清除 refresh cookie |
| GET | `/auth/me` | 当前用户 |
| GET / PATCH | `/users`、`/users/me` | 用户搜索、修改个人资料 |
| GET / POST | `/projects` | 项目列表 / 创建 |
| GET / PATCH / DELETE | `/projects/{id}` | 项目详情 / 更新 / 删除 |
| POST | `/projects/{id}/members` | 邀请已注册用户 |
| PATCH / DELETE | `/projects/{id}/members/{user_id}` | 调整角色 / 移除成员 |
| GET / POST | `/projects/{id}/tasks` | 任务列表 / 创建 |
| PATCH / DELETE | `/projects/{id}/tasks/{task_id}` | 更新 / 删除任务 |
| GET | `/tasks/mine` | 分配给我的任务 |
| GET | `/dashboard/summary` | 仪表盘聚合数据 |
| GET | `/health` | 健康检查（根路径） |

### 登录机制

- Access token（默认 30 分钟）只保存在前端内存中，不写入 `localStorage`。
- Refresh token（默认 7 天）放在 `httpOnly` + `SameSite=Lax` Cookie 中，路径限定为 `/api/v1/auth`。
- 页面刷新时通过 refresh cookie 静默恢复会话；Axios 在 401 时自动刷新并重放一次请求。

## 数据库与迁移

开发环境默认使用 `backend/teamflow.db`，无需额外配置。切换 PostgreSQL 只需改 `DATABASE_URL`：

```env
DATABASE_URL=postgresql+asyncpg://teamflow:teamflow@127.0.0.1:5432/teamflow
```

并安装 PostgreSQL 驱动：

```bash
pip install -e ".[postgres]"
```

新增/修改模型后生成迁移：

```bash
cd backend
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

> SQLite 的 Alembic 已开启 batch 模式，可用于后续加列、改约束等操作。

## Docker Compose

一条命令拉起 PostgreSQL、后端和 Nginx 前端：

```bash
cp .env.example .env        # 修改 SECRET_KEY / POSTGRES_PASSWORD
docker compose up --build
```

- 前端：<http://localhost:8080>
- API 文档：<http://localhost:8000/docs>
- 写入演示数据：`docker compose exec backend python -m app.seed`

容器启动时后端会自动执行 `alembic upgrade head`。生产部署请：

1. 使用强随机 `SECRET_KEY`，并将 `COOKIE_SECURE` 设为 `true`（配合 HTTPS）。
2. 把 CORS 白名单改成真实域名。
3. 使用托管 PostgreSQL，并定期备份。
4. 按需关闭或限制 `/docs` 与数据库端口的外网暴露。

## 环境变量

### 后端（`backend/.env`）

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `APP_NAME` | `TeamFlow API` | 应用名称 |
| `ENVIRONMENT` | `development` | `development` / `test` / `production` |
| `DEBUG` | `false` | 调试日志 |
| `SECRET_KEY` | 开发占位值 | JWT 签名密钥，生产必须更换 |
| `DATABASE_URL` | `sqlite+aiosqlite:///./teamflow.db` | 数据库连接串 |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | 逗号分隔的前端来源 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token 有效期 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token / Cookie 有效期 |
| `COOKIE_SECURE` | `false` | HTTPS 环境设为 `true` |
| `COOKIE_DOMAIN` | 空 | 需要跨子域共享登录时设置 |

### 前端

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `VITE_PORT` | `5173` | Vite 开发端口 |
| `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | 开发代理的后端地址 |

## 可继续扩展的方向

- 评论、@提醒、附件上传（S3 / 对象存储）
- WebSocket / SSE 实时通知与在线状态
- 刷新令牌服务端撤销列表、登录设备管理
- 角色权限细粒度化、审计日志
- Redis 限流、任务队列与邮件邀请
- Playwright 端到端测试与 CI（GitHub Actions）

---

如果这个脚手架帮你节省了搭建时间，直接在这个基础上加业务模块即可。后端新增模型 → 生成迁移 → 加 schema/service/route；前端新增 `views` + `api` + `router` 即可。
