import type { ProjectRole, TaskPriority, TaskStatus } from '@/types'

export const TASK_STATUS_META: Record<
  TaskStatus,
  { label: string; dot: string; soft: string; text: string }
> = {
  todo: {
    label: '待处理',
    dot: 'bg-ink-300',
    soft: 'bg-ink-900/5',
    text: 'text-ink-500',
  },
  in_progress: {
    label: '进行中',
    dot: 'bg-amber-500',
    soft: 'bg-amber-50',
    text: 'text-amber-700',
  },
  done: {
    label: '已完成',
    dot: 'bg-brand-500',
    soft: 'bg-brand-50',
    text: 'text-brand-700',
  },
}

export const TASK_PRIORITY_META: Record<
  TaskPriority,
  { label: string; className: string }
> = {
  low: { label: '低', className: 'bg-ink-900/5 text-ink-500' },
  medium: { label: '中', className: 'bg-sky-50 text-sky-700' },
  high: { label: '高', className: 'bg-amber-50 text-amber-700' },
  urgent: { label: '紧急', className: 'bg-red-50 text-red-700' },
}

export const ROLE_META: Record<ProjectRole, string> = {
  owner: '所有者',
  admin: '管理员',
  member: '成员',
}

export const PROJECT_COLORS = [
  '#0f9f7f',
  '#6366f1',
  '#f59e0b',
  '#ec4899',
  '#0ea5e9',
  '#8b5cf6',
]

export const TASK_STATUS_ORDER: TaskStatus[] = ['todo', 'in_progress', 'done']
