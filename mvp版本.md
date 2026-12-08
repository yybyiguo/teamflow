# 阶段一（MVP）技术设计 —— 数据模型与 API 契约

| 项目 | 内容 |
| --- | --- |
| 关联文档 | 《PRD-TeamFlow-团队任务协作平台》第 4、5、6、8 节 |
| 范围 | 仅阶段一（F1 认证 / F2 项目 / F3 成员 / F4 任务 / F5 看板 / F6 工作台） |
| 状态 | 已评审，供实现参照 |

> 本文档是后端实现的技术契约。实现时字段名、枚举值、接口路径必须与本文一致，前端联调与验收都以此为准。

---

## 1. 数据模型

### 1.1 表清单

| 表名 | 说明 | 所属功能 |
| --- | --- | --- |
| `users` | 用户 | F1 |
| `refresh_tokens` | 刷新令牌（可撤销） | F1 |
| `projects` | 项目 | F2 |
| `project_members` | 项目成员（多对多） | F3 |
| `tasks` | 任务 | F4 / F5 |

> 阶段二才引入 `comments / tags / task_tags / attachments / notifications / activity_logs`，本阶段**不要**提前建。

### 1.2 枚举定义

| 枚举 | 取值 |
| --- | --- |
| `ProjectStatus` | `active`（进行中）、`archived`（已归档） |
| `MemberRole` | `owner`、`member` |
| `TaskStatus` | `todo`、`in_progress`、`done` |
| `TaskPriority` | `low`、`medium`、`high`、`urgent` |

### 1.3 字段明细

#### users

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| id | int | PK 自增 | |
| email | varchar(255) | unique, not null, 索引 | 登录标识 |
| username | varchar(50) | unique, not null, 索引 | 昵称/登录标识 |
| password_hash | varchar(255) | not null | bcrypt 哈希，**绝不存明文** |
| avatar_url | varchar(500) | nullable | |
| bio | text | nullable | |
| is_active | bool | not null, 默认 true | 禁用用户（迭代 2 用） |
| token_version | int | not null, 默认 0 | 改密码时 +1，使旧 token 全部失效 |
| created_at | datetime | not null | UTC |
| updated_at | datetime | not null | 更新时自动刷新 |

#### refresh_tokens

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| id | int | PK 自增 | |
| user_id | int | FK→users.id, not null, 索引 | |
| token_hash | varchar(255) | unique, not null | 只存哈希，不存原始 token |
| expires_at | datetime | not null | |
| revoked | bool | not null, 默认 false | 登出/改密码置 true |
| created_at | datetime | not null | |

#### projects

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| id | int | PK 自增 | |
| name | varchar(50) | not null | 项目名 |
| key | varchar(20) | unique, not null, 索引 | 大写字母/数字/中划线，如 `TEAMFLOW` |
| description | text | nullable | |
| owner_id | int | FK→users.id, not null | 项目负责人 |
| status | enum | not null, 默认 active | active / archived |
| created_at / updated_at | datetime | not null | |

#### project_members

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| id | int | PK 自增 | |
| project_id | int | FK→projects.id, not null | |
| user_id | int | FK→users.id, not null | |
| role | enum | not null, 默认 member | owner / member |
| joined_at | datetime | not null | |

> 联合唯一约束：`(project_id, user_id)`，防止重复添加成员。

#### tasks

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| id | int | PK 自增 | |
| project_id | int | FK→projects.id, not null, 索引 | |
| title | varchar(100) | not null | |
| description | text | nullable | |
| status | enum | not null, 默认 todo | todo / in_progress / done |
| priority | enum | not null, 默认 medium | low / medium / high / urgent |
| assignee_id | int | FK→users.id, nullable, 索引 | 负责人，可为空 |
| creator_id | int | FK→users.id, not null | 创建者 |
| due_date | date | nullable | 截止日期 |
| deleted_at | datetime | nullable | 软删除标记，null 表示未删除 |
| created_at / updated_at | datetime | not null | |

> 索引：`(project_id)`、`(assignee_id)`、`(status)`；软删除用 `deleted_at`，查询默认过滤 `deleted_at IS NULL`。

---

## 2. 数据模型参考实现（SQLAlchemy 2.0）

```python
# backend/app/models.py
from datetime import datetime, date
from enum import Enum

from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    DateTime,
    Date,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase


class Base(DeclarativeBase):
    pass


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class MemberRole(str, Enum):
    OWNER = "owner"
    MEMBER = "member"


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    username: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    key: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(
        default=ProjectStatus.ACTIVE, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_project_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    role: Mapped[MemberRole] = mapped_column(default=MemberRole.MEMBER, nullable=False)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[TaskStatus] = mapped_column(default=TaskStatus.TODO, nullable=False)
    priority: Mapped[TaskPriority] = mapped_column(
        default=TaskPriority.MEDIUM, nullable=False
    )
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )
    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
```

> 关系（`relationship`）按需添加，例如 `Project.owner -> User`、`Task.creator / assignee -> User`。注意一个表对 `users` 存在多外键时，用 `foreign_keys` 明确指定，避免歧义。

---

## 3. API 通用约定

- 基础路径：`/api/v1`
- 认证：`Authorization: Bearer <access_token>`（除 `register / login / refresh` 外全部需要）
- 内容类型：`application/json`（附件上传除外）
- 统一响应：
  - 成功：`{ "data": ... }`
  - 失败：`{ "error": { "code": "TASK_NOT_FOUND", "message": "任务不存在", "details": null } }`
- 分页：`?page=1&page_size=20`，响应 `{ "items": [], "total": 0, "page": 1, "page_size": 20 }`
- 排序：`?sort_by=created_at&order=desc`（可选字段：`created_at`、`due_date`、`priority`）

### 3.1 错误码约定（常用）

| code | HTTP | 场景 |
| --- | --- | --- |
| `VALIDATION_ERROR` | 400 | 参数校验失败 |
| `INVALID_CREDENTIALS` | 401 | 登录失败 |
| `UNAUTHORIZED` | 401 | 未认证 / token 过期 |
| `FORBIDDEN` | 403 | 无权限 |
| `NOT_FOUND` | 404 | 资源不存在 |
| `CONFLICT` | 409 | 唯一键重复（邮箱/用户名/key/成员） |

---

## 4. API 接口定义

### 4.1 认证（F1）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/register` | 否 | 注册 |
| POST | `/api/v1/auth/login` | 否 | 登录 |
| POST | `/api/v1/auth/refresh` | 否 | 刷新令牌 |
| POST | `/api/v1/auth/logout` | 是 | 登出（撤销 refresh token） |
| GET | `/api/v1/users/me` | 是 | 获取当前用户 |
| PATCH | `/api/v1/users/me` | 是 | 更新个人资料 |
| POST | `/api/v1/users/me/password` | 是 | 修改密码 |

**注册** `POST /auth/register`
```json
// 请求
{ "email": "a@example.com", "username": "alice", "password": "Passw0rd123" }
// 响应 201
{ "data": { "access_token": "...", "refresh_token": "...", "user": { "id": 1, "email": "a@example.com", "username": "alice", "avatar_url": null, "bio": null } } }
```
规则：邮箱格式合法且唯一；用户名 3–50 字符且唯一；密码 ≥8 位且同时含字母和数字（前端 + 后端双重校验）。

**登录** `POST /auth/login`
```json
// 请求（邮箱或用户名二选一）
{ "login": "alice", "password": "Passw0rd123" }
// 响应 200
{ "data": { "access_token": "...", "refresh_token": "...", "user": { ... } } }
```
规则：失败统一返回 `INVALID_CREDENTIALS`「邮箱或密码错误」，不区分账号是否存在。

**刷新** `POST /auth/refresh`
```json
// 请求
{ "refresh_token": "..." }
// 响应 200
{ "data": { "access_token": "...", "refresh_token": "..." } }
```

**修改密码** `POST /users/me/password`
```json
// 请求
{ "old_password": "Passw0rd123", "new_password": "NewPass456" }
// 响应 204
```
规则：旧密码校验通过后，`token_version + 1` 并撤销该用户所有 refresh token。

### 4.2 项目（F2）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/v1/projects` | 是 | 我参与的项目列表 |
| POST | `/api/v1/projects` | 是 | 创建项目 |
| GET | `/api/v1/projects/{project_id}` | 是(成员) | 项目详情 |
| PATCH | `/api/v1/projects/{project_id}` | owner | 编辑项目 |
| POST | `/api/v1/projects/{project_id}/archive` | owner | 归档 |
| POST | `/api/v1/projects/{project_id}/unarchive` | owner | 恢复归档 |

**创建** `POST /projects`
```json
{ "name": "官网改版", "key": "WEB-REDESIGN", "description": "一季度官网改版项目" }
```
规则：创建者自动成为 owner 并写入 `project_members`；`key` 大写、唯一。

**列表** `GET /projects?status=active&page=1&page_size=20`
```json
{ "data": { "items": [{ "id": 1, "name": "官网改版", "key": "WEB-REDESIGN", "owner_id": 1, "status": "active", "member_count": 3, "task_count": 12 }], "total": 1, "page": 1, "page_size": 20 } }
```

### 4.3 项目成员（F3）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/v1/projects/{project_id}/members` | 是(成员) | 成员列表 |
| POST | `/api/v1/projects/{project_id}/members` | owner | 添加成员 |
| DELETE | `/api/v1/projects/{project_id}/members/{user_id}` | owner | 移除成员 |

**添加成员** `POST /projects/{id}/members`
```json
{ "email": "b@example.com" }   // 或 { "username": "bob" }
```
规则：用户必须存在；重复添加返回 `CONFLICT`；被添加用户成为 member。

**移除成员** `DELETE /projects/{id}/members/{user_id}`
规则：owner 不可被移除；移除后该用户对该项目的所有访问立即失效（403）。

### 4.4 任务（F4 / F5）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/v1/projects/{project_id}/tasks` | 是(成员) | 任务列表（筛选/分页/排序） |
| POST | `/api/v1/projects/{project_id}/tasks` | 是(成员) | 创建任务 |
| GET | `/api/v1/tasks/{task_id}` | 是(成员) | 任务详情 |
| PATCH | `/api/v1/tasks/{task_id}` | 是(成员) | 编辑任务（含状态/负责人） |
| DELETE | `/api/v1/tasks/{task_id}` | 是(成员) | 删除任务（软删除） |

**创建** `POST /projects/{id}/tasks`
```json
{ "title": "设计首页 Banner", "description": "移动端优先", "status": "todo", "priority": "high", "assignee_id": 2, "due_date": "2026-12-20" }
```
规则：`title` 必填 ≤100 字；`assignee_id` 若给出必须是该项目成员；`status/priority` 用枚举值。

**列表** `GET /projects/{id}/tasks?status=todo&priority=high&assignee_id=2&keyword=banner&sort_by=due_date&order=asc&page=1&page_size=20`
```json
{ "data": { "items": [{ "id": 1, "title": "设计首页 Banner", "status": "todo", "priority": "high", "assignee_id": 2, "creator_id": 1, "due_date": "2026-12-20", "created_at": "2026-12-08T10:00:00Z" }], "total": 1, "page": 1, "page_size": 20 } }
```
规则：`keyword` 模糊匹配标题或描述；筛选可组合；默认 `deleted_at IS NULL`；排序字段白名单。

**编辑** `PATCH /tasks/{id}`（部分更新，传哪些改哪些）
```json
{ "status": "in_progress" }   // 看板拖拽即调用此接口改 status
```
规则：改 `assignee_id` 需校验目标用户是成员；`status` 变更应写入活动日志（阶段二，但预留）。

**删除** `DELETE /tasks/{id}`
规则：仅创建者或项目 owner 可删；执行软删除（置 `deleted_at`），不物理删除。

### 4.5 工作台（F6）

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/v1/dashboard/my-tasks` | 是 | 我负责的未完成任务 |
| GET | `/api/v1/dashboard/created-tasks` | 是 | 我创建的任务 |
| GET | `/api/v1/dashboard/projects-summary` | 是 | 各项目完成率 |

**项目概览** `GET /dashboard/projects-summary`
```json
{ "data": { "items": [{ "project_id": 1, "name": "官网改版", "total": 12, "done": 4, "completion_rate": 33.3 }] } }
```
规则：`completion_rate = done / total`，`total = 0` 时返回 0，避免除零。

---

## 5. 请求/响应 Schema 参考实现（Pydantic v2）

```python
# backend/app/schemas.py
from datetime import datetime, date
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator

from .models import TaskStatus, TaskPriority


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not (any(c.isalpha() for c in v) and any(c.isdigit() for c in v)):
            raise ValueError("密码必须同时包含字母和数字")
        return v


class UserLogin(BaseModel):
    login: str  # 邮箱或用户名
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    username: str
    avatar_url: str | None = None
    bio: str | None = None


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50)
    avatar_url: str | None = None
    bio: str | None = None


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    key: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z0-9-]+$")
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    key: str
    description: str | None = None
    owner_id: int
    status: str


class MemberAdd(BaseModel):
    email: str | None = None
    username: str | None = None


class MemberOut(BaseModel):
    id: int
    user_id: int
    username: str
    email: EmailStr
    role: str
    joined_at: datetime


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str | None = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_id: int | None = None
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    due_date: date | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    title: str
    description: str | None = None
    status: TaskStatus
    priority: TaskPriority
    assignee_id: int | None = None
    creator_id: int
    due_date: date | None = None
    created_at: datetime
    updated_at: datetime


class PageResult(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
```

> 依赖：`pydantic[email]`（EmailStr 需要 `email-validator`）。

---

## 6. 权限校验点汇总（必须逐点落实）

| 校验点 | 规则 |
| --- | --- |
| 登录态 | 所有受保护接口要求有效 access token，否则 401 |
| 项目访问 | 非项目成员访问项目/任务接口一律 403 |
| 项目写操作 | 编辑/归档/成员管理仅 owner |
| 成员添加 | 仅 owner；目标用户必须存在；重复添加 409 |
| 成员移除 | 仅 owner；owner 不可移除 |
| 任务创建/编辑 | 项目成员均可；`assignee_id` 必须为项目成员 |
| 任务删除 | 仅创建者或项目 owner（软删除） |
| 密码修改 | 校验旧密码；`token_version+1` 并撤销 refresh token |

---

## 7. 建议实现顺序（非工期承诺）

1. 建后端骨架 + 数据库连接 + Alembic 迁移 + `models.py`。
2. 实现认证模块（注册/登录/refresh/me/改密码）+ 统一响应与错误码。
3. 项目 + 成员模块。
4. 任务模块（含筛选分页排序）。
5. 工作台模块。
6. 单元测试（pytest）覆盖认证与任务 CRUD、权限。
7. 前端骨架 + 登录注册页 + 项目/看板页，前后端联调。
8. 对照 PRD 附录 A 跑 6 条 Smoke Test。

---

*本文档与 PRD 同为验收依据。接口路径、字段、枚举如有变更需先同步本文并经产品经理确认。*
