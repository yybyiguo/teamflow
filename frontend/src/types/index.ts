export type ProjectStatus = 'active' | 'archived'
export type MemberRole = 'owner' | 'member'
export type TaskStatus = 'todo' | 'in_progress' | 'done'
export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent'

export interface User {
  id: number
  email: string
  username: string
  avatar_url: string | null
  bio: string | null
}

export interface TokenPair {
  access_token: string
  refresh_token: string
}

export interface AuthResponse extends TokenPair {
  user: User
}

export interface LoginPayload {
  login: string
  password: string
}

export interface RegisterPayload {
  email: string
  username: string
  password: string
}

export interface Project {
  id: number
  name: string
  key: string
  description: string | null
  owner_id: number
  status: ProjectStatus
  created_at: string
  updated_at: string
  member_count: number
  task_count: number
  done_task_count: number
}

export interface ProjectMember {
  id: number
  user_id: number
  username: string
  email: string
  role: MemberRole
  joined_at: string
}

export interface ProjectPayload {
  name: string
  key: string
  description?: string | null
}

export interface ProjectUpdatePayload {
  name?: string
  description?: string | null
}

export interface MemberPayload {
  email?: string
  username?: string
}

export interface Tag {
  id: number
  project_id: number
  name: string
  color: string
  created_at: string
}

export interface TagPayload {
  name: string
  color?: string
}

export interface Task {
  id: number
  project_id: number
  title: string
  description: string | null
  status: TaskStatus
  priority: TaskPriority
  assignee_id: number | null
  creator_id: number
  due_date: string | null
  created_at: string
  updated_at: string
  tags: Tag[]
}

export interface TaskPayload {
  title: string
  description?: string | null
  status?: TaskStatus
  priority?: TaskPriority
  assignee_id?: number | null
  due_date?: string | null
  tag_ids?: number[]
}

export interface CommentUser {
  id: number
  username: string
  avatar_url: string | null
}

export interface TaskComment {
  id: number
  task_id: number
  body: string
  author: CommentUser
  mentions: CommentUser[]
  created_at: string
}

export type ActivityAction =
  | 'created'
  | 'updated'
  | 'commented'
  | 'attachment_added'
  | 'attachment_removed'
  | 'tag_added'
  | 'tag_removed'

export interface TaskActivity {
  id: number
  task_id: number
  actor_id: number | null
  actor_username: string | null
  action: ActivityAction
  field: string | null
  from_value: string | null
  to_value: string | null
  created_at: string
}

export type NotificationType = 'assigned' | 'status_changed' | 'comment' | 'mention'

export interface AppNotification {
  id: number
  type: NotificationType
  task_id: number | null
  project_id: number | null
  message: string
  is_read: boolean
  created_at: string
}

export interface Attachment {
  id: number
  task_id: number
  uploader_id: number
  file_name: string
  content_type: string
  size_bytes: number
  created_at: string
}

export interface ProjectSummaryItem {
  project_id: number
  name: string
  total: number
  done: number
  completion_rate: number
}

export interface ProjectsSummary {
  items: ProjectSummaryItem[]
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
