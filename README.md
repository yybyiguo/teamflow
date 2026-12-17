# TeamFlow

一个按《阶段一（MVP）技术设计》实现的 **FastAPI + Vue 3** 团队任务协作平台基础框架。内置账号认证、项目、成员、任务看板和工作台，接口字段、枚举与路径与 [mvp版本.md](mvp版本.md) 保持一致。

![TeamFlow 概览](docs/dashboard.png)

## 功能

- **账号体系**：邮箱/用户名登录、注册、可撤销 Refresh Token、修改密码、个人资料。
- **项目**：唯一 `key`、项目描述、归档/恢复、所有者与成员权限。
- **成员**：邀请已注册用户、成员列表、移除成员；所有者不可被移除。
- **任务看板**：待处理 / 进行中 / 已完成三列，支持优先级、负责人、截止日期、筛选、排序、分页与软删除。
- **任务评论**：纯文本评论（保留换行）、`@用户名` 提及项目成员、作者或项目所有者可删除。
- **标签**：项目级标签 CRUD，任务多标签，按标签 / 截止日期区间筛选。
- **附件**：本地磁盘存储，单文件 10MB、扩展名白名单，支持上传 / 下载 / 删除。
- **站内通知**：指派给我、参与任务状态变更、评论 @我、我创建的任务有新评论；顶栏铃铛 30s 轮询未读数。
- **活动日志**：任务创建、字段变更、标签变更、评论、附件增删自动记录时间线。
- **工作台**：我的待办、我创建的任务、项目完成率三组接口。
- **统一契约**：`{"data": ...}` / `{"error": {"code", "message", "details"}}`，分页结构 `items / total / page / page_size`。
- **工程化**：Alembic、pytest、Ruff、Vitest、Docker Compose、响应式前端。

| 登录 | 项目看板 |
| --- | --- |
| ![登录](docs/login.png) | ![项目看板](docs/kanban.png) |

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | FastAPI、Pydantic v2、SQLAlchemy 2.0（async）、Alembic、PyJWT、bcrypt |
| 数据库 | 开发与生产均使用 PostgreSQL 17（asyncpg）；SQLite 作为零依赖离线备选 |
| 前端 | Vue 3.5、TypeScript、Vite 7、Pinia、Vue Router、Tailwind CSS 4、Axios、Lucide |
| 测试 | pytest、pytest-asyncio、httpx、Vitest、@vue/test-utils |
| 部署 | Docker Compose、Nginx、PostgreSQL |

## MVP 契约对齐

| 项目 | 实现 |
| --- | --- |
| 主键 | 全部使用 `int` 自增（`users / refresh_tokens / projects / project_members / tasks`） |
| 用户 | `email`、`username`、`password_hash`、`avatar_url`、`bio`、`is_active`、`token_version` |
| 密码 | bcrypt（cost 12） |
| 登录 | 支持邮箱或用户名；失败统一 `INVALID_CREDENTIALS` |
| 刷新令牌 | `refresh_tokens` 表存 SHA-256 哈希；刷新时轮换，旧 token 立即撤销 |
| 修改密码 | `token_version + 1`，撤销全部 Refresh Token，旧 Access Token 立即失效 |
| 角色 | `owner` / `member`，无 `admin` |
| 项目 | `key` 唯一索引；归档/恢复使用独立接口 |
| 任务 | `creator_id`、`deleted_at` 软删除；列表默认过滤已删除；支持 `status / priority / assignee_id / keyword / sort_by / order / page / page_size` |
| 响应 | `{"data": ...}`；错误统一 `{"error": {"code", "message", "details"}}` |
| 权限 | 非项目成员访问项目/任务返回 `403`；而非静默返回空数据 |

## 目录结构

```text
teamflow/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # auth / users / projects / tasks / comments / attachments / notifications / tags / dashboard
│   │   ├── core/            # 配置、bcrypt + JWT、异常、日志、中间件
│   │   ├── db/              # Base、异步会话
│   │   ├── models/          # 用户、项目、任务、评论、标签、附件、通知、活动日志
│   │   ├── schemas/         # 统一响应与请求模型
│   │   ├── services/        # 权限、序列化、令牌、评论/标签/附件/通知
│   │   ├── main.py
│   │   └── seed.py
│   ├── alembic/             # 迁移（MVP + 阶段二协作表）
│   └── tests/               # 30 个接口/权限测试
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios 封装、Refresh 重试、各模块接口
│   │   ├── components/      # UI、布局、项目、任务组件
│   │   ├── layouts/         # 登录布局、工作台布局
│   │   ├── lib/             # token 存储、格式化、错误处理
│   │   ├── router/          # 路由与登录守卫
│   │   ├── stores/          # Pinia: auth / toast
│   │   ├── types/           # 与后端契约一致的类型
│   │   └── views/           # 登录、注册、概览、项目、任务、设置
│   ├── nginx.conf
│   └── vite.config.ts
├── mvp版本.md               # 阶段一技术契约（验收依据）
├── docker-compose.yml
└── README.md
```

## 快速开始

环境要求：**Python 3.11+**、**Node.js 20+**、**pnpm 9+**（当前以 Python 3.14 / Node 24 / pnpm 11 验证）。

### 1. 后端

先在**仓库根目录**启动 PostgreSQL（首次会拉取镜像）：

```bash
docker compose up -d db
```

再安装后端依赖：

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -e ".[dev,postgres]"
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
- Swagger：<http://127.0.0.1:8000/docs>

> 如果只想离线调试、不启动 Docker，可把 `.env` 的 `DATABASE_URL` 换成 `sqlite+aiosqlite:///./teamflow.db`，其余步骤不变。

### 2. 前端

```bash
cd frontend
pnpm install
pnpm dev
```

打开 <http://127.0.0.1:5173>。

### 3. 演示账号

```text
邮箱：demo@teamflow.dev
用户名：林小满
密码：Demo123456
```

`python -m app.seed` 还会创建：

| 邮箱 | 用户名 | 密码 |
| --- | --- | --- |
| `lin@teamflow.dev` | 林知远 | `Demo123456` |
| `chen@teamflow.dev` | 陈可 | `Demo123456` |

> 端口冲突时可临时改端口：
>
> ```powershell
> uvicorn app.main:app --reload --port 8010
> $env:VITE_PORT="5174"; $env:VITE_API_PROXY_TARGET="http://127.0.0.1:8010"; pnpm dev
> ```

## 测试与质量检查

```bash
# 后端
cd backend
.venv/Scripts/ruff check app tests     # macOS/Linux: .venv/bin/ruff
.venv/Scripts/pytest                    # 31 passed

# 前端
cd frontend
pnpm typecheck
pnpm test                               # 10 passed
pnpm build
```

### 后端测试数据库

pytest 默认让每个用例使用**内存 SQLite**，零依赖、速度快。若要在 PostgreSQL 上运行，先创建独立的测试库（库名必须以 `_test` 结尾，否则测试会拒绝执行，避免误删开发数据）：

```bash
docker exec teamflow-db-1 psql -U teamflow -d teamflow -c "CREATE DATABASE teamflow_test;"
```

然后在 `backend/.env` 中设置：

```
TEST_DATABASE_URL=postgresql+asyncpg://teamflow:teamflow@127.0.0.1:5432/teamflow_test
```

pytest 启动时会打印当前使用的数据库，便于确认：

```
test database: postgresql+asyncpg://teamflow:***@127.0.0.1:5432/teamflow_test
```

每个用例运行前会 `drop_all` + `create_all` 重建全部表，用例之间互不影响。

### E2E 测试（Playwright）

端到端测试会启动真实的前后端与独立的 PostgreSQL 库，用 Chromium 模拟用户操作。

```bash
cd frontend

# 首次：安装浏览器内核
node_modules/.bin/playwright install chromium

# 首次：创建 E2E 数据库
docker exec teamflow-db-1 psql -U teamflow -d teamflow -c "CREATE DATABASE teamflow_e2e;"

# 运行（自动重置 E2E 库 → 迁移 → seed → 启动前后端）
node_modules/.bin/playwright test

# 交互式 UI 模式，能看到每一步操作，推荐调试时使用
node_modules/.bin/playwright test --ui

# 只看浏览器窗口执行
node_modules/.bin/playwright test --headed
```

约定：

- E2E 后端运行在 `8011`、前端 `5175`，与开发端口（`8000` / `5173`）隔离；
- 每次运行前会重建 `teamflow_e2e` 的 `public` schema，脚本会校验库名以 `_e2e` 结尾，避免误删开发库；
- 附件写入 `backend/uploads-e2e`；
- 失败时自动保留 trace / 截图 / 视频，报告输出到 `frontend/playwright-report`。

## API 一览

统一前缀 `/api/v1`。除 `register / login / refresh` 外，所有接口都需要 `Authorization: Bearer <access_token>`。

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/auth/register` | 否 | 注册并返回 token + user |
| POST | `/auth/login` | 否 | 邮箱/用户名 + 密码 |
| POST | `/auth/refresh` | 否 | 请求体 `{refresh_token}`，轮换 token |
| POST | `/auth/logout` | 是 | 撤销传入的 refresh token |
| GET | `/users/me` | 是 | 当前用户 |
| PATCH | `/users/me` | 是 | 修改用户名/头像/简介 |
| POST | `/users/me/password` | 是 | 修改密码，撤销全部会话 |
| GET / POST | `/projects` | 是 | 我参与的项目 / 创建项目 |
| GET / PATCH | `/projects/{id}` | 成员 / owner | 项目详情 / 编辑 |
| POST | `/projects/{id}/archive` | owner | 归档 |
| POST | `/projects/{id}/unarchive` | owner | 恢复 |
| GET / POST | `/projects/{id}/members` | 成员 / owner | 成员列表 / 添加成员 |
| DELETE | `/projects/{id}/members/{user_id}` | owner | 移除成员 |
| GET / POST | `/projects/{id}/tasks` | 成员 | 任务列表（标签/截止区间/排序/分页）/ 创建 |
| GET / PATCH / DELETE | `/tasks/{id}` | 成员 | 任务详情 / 编辑 / 软删除（删除仅创建者或 owner） |
| GET / POST | `/tasks/{id}/comments` | 成员 | 评论分页列表 / 发表评论（解析 `@用户名`） |
| DELETE | `/comments/{id}` | 作者 / owner | 删除评论 |
| GET | `/tasks/{id}/activities` | 成员 | 任务活动日志（倒序分页） |
| GET / POST | `/projects/{id}/tags` | 成员 | 项目标签列表 / 创建 |
| PATCH / DELETE | `/tags/{id}` | 成员 | 重命名（可改色）/ 删除标签 |
| GET / POST | `/tasks/{id}/attachments` | 成员 | 附件列表 / 上传（multipart `file`，≤10MB） |
| GET | `/attachments/{id}/download` | 成员 | 下载附件 |
| DELETE | `/attachments/{id}` | 上传者 / owner | 删除附件并清理磁盘文件 |
| GET | `/notifications` | 是 | 通知分页列表（`unread=true` 仅未读） |
| GET | `/notifications/unread-count` | 是 | 未读数 |
| PATCH | `/notifications/{id}/read` | 是 | 标记单条已读 |
| POST | `/notifications/read-all` | 是 | 全部标记已读 |
| GET | `/dashboard/my-tasks` | 是 | 我负责的未完成任务 |
| GET | `/dashboard/created-tasks` | 是 | 我创建的任务 |
| GET | `/dashboard/projects-summary` | 是 | 各项目完成率 |
| GET | `/health` | 否 | 健康检查 |

### 响应示例

```json
// 成功
{ "data": { "id": 1, "key": "WEBSITE", "name": "官网体验改版" } }

// 失败
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "参数校验失败",
    "details": [{ "field": "title", "message": "String should have at most 100 characters" }]
  }
}
```

## 认证与令牌

- Access Token：JWT，默认 30 分钟，载荷包含 `sub`（用户 ID）和 `ver`（`token_version`）。
- Refresh Token：随机不透明字符串，默认 7 天；数据库只保存 SHA-256 哈希。
- 每次刷新都会撤销旧 Refresh Token 并返回新的一对 token（轮换）。
- 修改密码会把 `token_version + 1`，撤销该用户全部 Refresh Token，旧 Access Token 因版本不匹配立即失效。

> **存储说明**：MVP 契约把 `refresh_token` 放在响应体中，因此参考前端将 access/refresh token 存在 `localStorage`。如果安全等级更高，建议下一阶段把 Refresh Token 改为 `httpOnly + SameSite` Cookie，并同步修改契约。

## 数据库与迁移

开发环境默认使用 PostgreSQL（由 `docker-compose.yml` 的 `db` 服务提供，仅绑定 `127.0.0.1:5432`）。首次使用：

```bash
# 仓库根目录
docker compose up -d db

# backend/
pip install -e ".[dev,postgres]"
alembic upgrade head
python -m app.seed
```

如需退回 SQLite（零依赖、适合离线调试），把 `DATABASE_URL` 改成：

```env
DATABASE_URL=sqlite+aiosqlite:///./teamflow.db
```

新增/修改模型后：

```bash
cd backend
alembic revision --autogenerate -m "describe change"
alembic upgrade head
alembic check        # 校验模型与迁移是否已同步
```

> 迁移同时兼容 PostgreSQL 与 SQLite：SQLite 使用 batch 模式，PostgreSQL 使用事务化 DDL；CI 会在 PostgreSQL 17 上执行 `upgrade head` 与 `alembic check`。

## Docker Compose

```bash
cp .env.example .env        # 修改 SECRET_KEY / POSTGRES_PASSWORD
docker compose up --build
```

- 前端：<http://localhost:8080>
- API 文档：<http://localhost:8000/docs>
- 数据库：`db` 服务暴露 `127.0.0.1:5432`，宿主机上的本地后端可直接连接
- 附件：`uploads` 命名卷挂载到后端容器的 `/app/uploads`
- 写入演示数据：`docker compose exec backend python -m app.seed`

容器启动时后端会自动执行 `alembic upgrade head`。生产部署请：

1. 使用强随机 `SECRET_KEY`。
2. 将 CORS 白名单改成真实域名。
3. 使用托管 PostgreSQL 并定期备份。
4. 按需关闭或限制 `/docs` 与数据库端口的外网暴露。
5. 如前所述，考虑将 Refresh Token 迁移到 httpOnly Cookie。

## 环境变量

### 后端（`backend/.env`）

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `APP_NAME` | `TeamFlow API` | 应用名称 |
| `ENVIRONMENT` | `development` | `development` / `test` / `production` |
| `DEBUG` | `false` | 调试日志 |
| `SECRET_KEY` | 开发占位值 | JWT 签名密钥，生产必须更换 |
| `DATABASE_URL` | `postgresql+asyncpg://teamflow:teamflow@127.0.0.1:5432/teamflow` | 数据库连接串，可切回 SQLite |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | 逗号分隔的前端来源 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access Token 有效期 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh Token / 会话有效期 |
| `UPLOAD_DIR` | `backend/uploads`（相对路径以 `backend/` 为基准） | 附件存储目录 |
| `MAX_UPLOAD_SIZE_BYTES` | `10485760` | 单文件大小上限（10MB） |

### 前端

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `VITE_PORT` | `5173` | Vite 开发端口 |
| `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | 开发代理的后端地址 |

## 可继续扩展

- 富文本 / Markdown 评论、评论编辑、全文检索（PostgreSQL `tsvector`）
- 附件云存储（S3 / OSS）与图片缩略图、在线预览
- 通知实时推送（WebSocket）、邮件 / 短信通知
- 项目成员角色细粒度化、标签统计报表
- Playwright E2E 与 CI
- 密码找回、邮件邀请

---

契约文档：[mvp版本.md](mvp版本.md)；后端入口：[backend/app/main.py](backend/app/main.py)；前端路由：[frontend/src/router/index.ts](frontend/src/router/index.ts)。
