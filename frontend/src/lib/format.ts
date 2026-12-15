const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/

function toDate(value: string): Date {
  return new Date(DATE_ONLY.test(value) ? `${value}T00:00:00` : value)
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return '未设置'
  const date = toDate(value)
  if (Number.isNaN(date.getTime())) return '未设置'
  const options: Intl.DateTimeFormatOptions = {
    month: 'short',
    day: 'numeric',
  }
  if (date.getFullYear() !== new Date().getFullYear()) {
    options.year = 'numeric'
  }
  return new Intl.DateTimeFormat('zh-CN', options).format(date)
}

export function formatFullDate(value: string | null | undefined): string {
  if (!value) return '—'
  const date = toDate(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(date)
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const date = toDate(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('zh-CN', {
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function formatFileSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let value = bytes
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${index === 0 || value >= 10 ? Math.round(value) : value.toFixed(1)} ${units[index]}`
}

export function dueMeta(
  dueDate: string | null | undefined,
  status?: string,
): { label: string; tone: 'danger' | 'warning' | 'muted' } {
  if (!dueDate) return { label: '无截止日期', tone: 'muted' }
  if (status === 'done') return { label: formatDate(dueDate), tone: 'muted' }

  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const due = toDate(dueDate)
  due.setHours(0, 0, 0, 0)
  const days = Math.round((due.getTime() - today.getTime()) / 86_400_000)

  if (days < 0) return { label: `已逾期 ${Math.abs(days)} 天`, tone: 'danger' }
  if (days === 0) return { label: '今天到期', tone: 'danger' }
  if (days === 1) return { label: '明天到期', tone: 'warning' }
  if (days <= 3) return { label: `${days} 天后到期`, tone: 'warning' }
  return { label: formatDate(dueDate), tone: 'muted' }
}

export function initials(name: string): string {
  const trimmed = name.trim()
  if (!trimmed) return '?'
  if (/\s/.test(trimmed)) {
    return trimmed
      .split(/\s+/)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase() ?? '')
      .join('')
  }
  return trimmed.slice(0, 2)
}

const AVATAR_PALETTE = [
  { background: '#d1fae5', color: '#065f46' },
  { background: '#e0e7ff', color: '#3730a3' },
  { background: '#fef3c7', color: '#92400e' },
  { background: '#fce7f3', color: '#9d174d' },
  { background: '#cffafe', color: '#155e75' },
  { background: '#ede9fe', color: '#5b21b6' },
]

export function avatarStyle(name: string): { background: string; color: string } {
  let hash = 0
  for (const char of name) hash = (hash * 31 + char.charCodeAt(0)) | 0
  const palette = AVATAR_PALETTE[Math.abs(hash) % AVATAR_PALETTE.length]
  return palette ?? AVATAR_PALETTE[0]!
}

export function progressPercent(completed: number, total: number): number {
  if (total <= 0) return 0
  return Math.min(100, Math.round((completed / total) * 100))
}

const PROJECT_ACCENTS = [
  { solid: '#0f9f7f', soft: '#0f9f7f1a' },
  { solid: '#6366f1', soft: '#6366f11a' },
  { solid: '#f59e0b', soft: '#f59e0b1a' },
  { solid: '#ec4899', soft: '#ec48991a' },
  { solid: '#0ea5e9', soft: '#0ea5e91a' },
  { solid: '#8b5cf6', soft: '#8b5cf61a' },
]

export function projectAccent(key: string): { solid: string; soft: string } {
  let hash = 0
  for (const char of key) hash = (hash * 31 + char.charCodeAt(0)) | 0
  return PROJECT_ACCENTS[Math.abs(hash) % PROJECT_ACCENTS.length] ?? PROJECT_ACCENTS[0]!
}

export function greeting(date = new Date()): string {
  const hour = date.getHours()
  if (hour < 6) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
}

export function firstName(name: string): string {
  const trimmed = name.trim()
  if (!trimmed) return '朋友'
  if (/\s/.test(trimmed)) return trimmed.split(/\s+/)[0] ?? trimmed
  return trimmed.length > 2 ? trimmed.slice(-2) : trimmed
}

export function todayLabel(date = new Date()): string {
  return new Intl.DateTimeFormat('zh-CN', {
    month: 'long',
    day: 'numeric',
    weekday: 'long',
  }).format(date)
}
