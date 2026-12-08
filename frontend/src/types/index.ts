export type ProjectRole = 'owner' | 'admin' | 'member'
export type ProjectStatus = 'active' | 'archived'
export type TaskStatus = 'todo' | 'in_progress' | 'done'
export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent'

export interface User {
  id: string
  email: string
  full_name: string
  avatar_url: string | null
  is_active?: boolean
  created_at?: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface LoginPayload {
  email: string
  password: string
}

export interface RegisterPayload {
  email: string
  full_name: string
  password: string
}

export interface Project {
  id: string
  name: string
  description: string | null
  color: string
  status: ProjectStatus
  due_date: string | null
  owner_id: string
  created_at: string
  updated_at: string
  role: ProjectRole
  member_count: number
  task_count: number
  completed_task_count: number
}

export interface ProjectMember {
  user: User
  role: ProjectRole
  joined_at: string
}

export interface ProjectDetail extends Project {
  members: ProjectMember[]
}

export interface ProjectPayload {
  name: string
  description?: string | null
  color?: string
  due_date?: string | null
}

export interface ProjectUpdatePayload {
  name?: string
  description?: string | null
  color?: string
  status?: ProjectStatus
  due_date?: string | null
}

export interface MemberPayload {
  email: string
  role: ProjectRole
}

export interface Task {
  id: string
  project_id: string
  project_name: string | null
  title: string
  description: string | null
  status: TaskStatus
  priority: TaskPriority
  due_date: string | null
  assignee: User | null
  created_by: User
  created_at: string
  updated_at: string
}

export interface TaskPayload {
  title: string
  description?: string | null
  status?: TaskStatus
  priority?: TaskPriority
  assignee_id?: string | null
  due_date?: string | null
}

export interface DashboardSummary {
  total_projects: number
  active_projects: number
  total_tasks: number
  completed_tasks: number
  overdue_tasks: number
  due_this_week: number
  tasks_by_status: Record<TaskStatus, number>
  recent_projects: Project[]
  my_open_tasks: Task[]
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
