"""Import every model so Alembic and ``Base.metadata`` see the full schema."""

from app.models.activity import TaskActivity
from app.models.attachment import Attachment
from app.models.comment import CommentMention, TaskComment
from app.models.notification import Notification
from app.models.project import Project, ProjectMember
from app.models.tag import Tag, TaskTag
from app.models.task import Task
from app.models.user import RefreshToken, User

__all__ = [
    "Attachment",
    "CommentMention",
    "Notification",
    "Project",
    "ProjectMember",
    "RefreshToken",
    "Tag",
    "Task",
    "TaskActivity",
    "TaskComment",
    "TaskTag",
    "User",
]
