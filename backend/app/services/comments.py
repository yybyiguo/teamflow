"""Task comments with ``@username`` mention resolution."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.models.comment import CommentMention, TaskComment
from app.models.project import ProjectMember
from app.models.user import User
from app.schemas.comment import CommentOut, CommentUser

MENTION_PATTERN = re.compile(r"@([\w\-\u4e00-\u9fa5]{1,50})")


def extract_mention_names(body: str) -> list[str]:
    """Return mention tokens in order of appearance, without duplicates."""
    names: list[str] = []
    for match in MENTION_PATTERN.finditer(body):
        name = match.group(1)
        if name not in names:
            names.append(name)
    return names


async def resolve_mentions(
    db: AsyncSession, project_id: int, body: str
) -> list[User]:
    """Resolve ``@username`` tokens that belong to project members only."""
    names = extract_mention_names(body)
    if not names:
        return []
    users = (
        (
            await db.execute(
                select(User)
                .join(ProjectMember, ProjectMember.user_id == User.id)
                .where(
                    ProjectMember.project_id == project_id,
                    User.username.in_(names),
                )
            )
        )
        .scalars()
        .all()
    )
    by_name = {user.username: user for user in users}
    return [by_name[name] for name in names if name in by_name]


def comment_to_out(comment: TaskComment) -> CommentOut:
    return CommentOut(
        id=comment.id,
        task_id=comment.task_id,
        body=comment.body,
        author=CommentUser.model_validate(comment.author),
        mentions=[CommentUser.model_validate(mention.user) for mention in comment.mentions],
        created_at=comment.created_at,
    )


async def get_comment_or_404(db: AsyncSession, comment_id: int) -> TaskComment:
    comment = await db.scalar(
        select(TaskComment)
        .where(TaskComment.id == comment_id)
        .execution_options(populate_existing=True)
    )
    if comment is None:
        raise ApiError(404, "NOT_FOUND", "评论不存在")
    return comment


def build_comment(
    task_id: int, author: User, body: str, mentioned: list[User]
) -> TaskComment:
    comment = TaskComment(task_id=task_id, author_id=author.id, body=body)
    comment.mentions = [CommentMention(user_id=user.id) for user in mentioned]
    return comment
