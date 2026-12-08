"""Seed a demo account with projects, teammates and tasks.

Usage (from ``backend/``)::

    python -m app.seed

Safe to run repeatedly: if the demo user already exists the script exits.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import AsyncSessionLocal, engine
from app.models.enums import MemberRole, ProjectStatus, TaskPriority, TaskStatus
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.models.user import User

DEMO_EMAIL = "demo@teamflow.dev"
DEMO_PASSWORD = "Demo123456"


async def seed() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        existing = await session.scalar(select(User).where(User.email == DEMO_EMAIL))
        if existing:
            print(f"Seed skipped: {DEMO_EMAIL} already exists.")
            print(f"Login with {DEMO_EMAIL} / {DEMO_PASSWORD}")
            return

        today = datetime.now(UTC).date()
        password = hash_password(DEMO_PASSWORD)
        demo = User(
            email=DEMO_EMAIL,
            username="林小满",
            password_hash=password,
            bio="产品设计师，专注把复杂的事情做简单。",
        )
        lin = User(
            email="lin@teamflow.dev",
            username="林知远",
            password_hash=password,
            bio="前端工程师，喜欢打磨细节。",
        )
        chen = User(
            email="chen@teamflow.dev",
            username="陈可",
            password_hash=password,
            bio="项目经理，负责让节奏保持清晰。",
        )
        session.add_all([demo, lin, chen])
        await session.flush()

        website = Project(
            name="官网体验改版",
            key="WEBSITE",
            description="重新梳理官网信息架构，完成首页与定价页的视觉和文案升级。",
            owner_id=demo.id,
            status=ProjectStatus.ACTIVE,
        )
        mobile = Project(
            name="移动端 2.0",
            key="MOBILE",
            description="围绕任务收件箱重做移动端核心流程，补齐离线能力。",
            owner_id=demo.id,
            status=ProjectStatus.ACTIVE,
        )
        brand = Project(
            name="品牌视觉升级",
            key="BRAND",
            description="从 Logo 到设计规范，建立统一、有辨识度的品牌语言。",
            owner_id=lin.id,
            status=ProjectStatus.ACTIVE,
        )
        session.add_all([website, mobile, brand])
        await session.flush()

        session.add_all(
            [
                ProjectMember(
                    project_id=website.id, user_id=demo.id, role=MemberRole.OWNER
                ),
                ProjectMember(
                    project_id=website.id, user_id=lin.id, role=MemberRole.MEMBER
                ),
                ProjectMember(
                    project_id=website.id, user_id=chen.id, role=MemberRole.MEMBER
                ),
                ProjectMember(
                    project_id=mobile.id, user_id=demo.id, role=MemberRole.OWNER
                ),
                ProjectMember(
                    project_id=mobile.id, user_id=chen.id, role=MemberRole.MEMBER
                ),
                ProjectMember(
                    project_id=brand.id, user_id=lin.id, role=MemberRole.OWNER
                ),
                ProjectMember(
                    project_id=brand.id, user_id=demo.id, role=MemberRole.MEMBER
                ),
            ]
        )

        tasks = [
            Task(
                project_id=website.id,
                title="梳理首页信息架构",
                description="输出新版首页的模块清单与优先级，和增长团队对齐。",
                status=TaskStatus.DONE,
                priority=TaskPriority.HIGH,
                assignee_id=demo.id,
                creator_id=demo.id,
                due_date=today - timedelta(days=3),
            ),
            Task(
                project_id=website.id,
                title="首页视觉稿 v2",
                description="按新的品牌色完成桌面端与移动端两套稿子。",
                status=TaskStatus.IN_PROGRESS,
                priority=TaskPriority.URGENT,
                assignee_id=chen.id,
                creator_id=demo.id,
                due_date=today + timedelta(days=2),
            ),
            Task(
                project_id=website.id,
                title="定价页文案打磨",
                description="把套餐差异讲清楚，补一版 FAQ。",
                status=TaskStatus.TODO,
                priority=TaskPriority.MEDIUM,
                assignee_id=lin.id,
                creator_id=demo.id,
                due_date=today + timedelta(days=6),
            ),
            Task(
                project_id=website.id,
                title="埋点方案评审",
                status=TaskStatus.TODO,
                priority=TaskPriority.LOW,
                creator_id=lin.id,
                due_date=today + timedelta(days=9),
            ),
            Task(
                project_id=mobile.id,
                title="任务收件箱交互原型",
                description="覆盖筛选、批量操作和空状态。",
                status=TaskStatus.DONE,
                priority=TaskPriority.HIGH,
                assignee_id=demo.id,
                creator_id=demo.id,
                due_date=today - timedelta(days=1),
            ),
            Task(
                project_id=mobile.id,
                title="离线缓存技术方案",
                description="评估 SQLite 与增量同步的取舍。",
                status=TaskStatus.IN_PROGRESS,
                priority=TaskPriority.HIGH,
                assignee_id=chen.id,
                creator_id=demo.id,
                due_date=today + timedelta(days=10),
            ),
            Task(
                project_id=mobile.id,
                title="推送通知权限引导",
                status=TaskStatus.TODO,
                priority=TaskPriority.MEDIUM,
                assignee_id=demo.id,
                creator_id=demo.id,
                due_date=today + timedelta(days=15),
            ),
            Task(
                project_id=brand.id,
                title="Logo 三方向探索",
                description="分别对应专业、亲和、先锋三种品牌气质。",
                status=TaskStatus.IN_PROGRESS,
                priority=TaskPriority.URGENT,
                assignee_id=lin.id,
                creator_id=lin.id,
                due_date=today + timedelta(days=1),
            ),
            Task(
                project_id=brand.id,
                title="设计 Token 整理",
                status=TaskStatus.TODO,
                priority=TaskPriority.MEDIUM,
                assignee_id=demo.id,
                creator_id=lin.id,
                due_date=today + timedelta(days=20),
            ),
        ]
        session.add_all(tasks)
        await session.commit()

    print("Seed complete.")
    print(f"Login with {DEMO_EMAIL} / {DEMO_PASSWORD}")
    print("Teammates: lin@teamflow.dev, chen@teamflow.dev (same password)")


if __name__ == "__main__":
    asyncio.run(seed())
