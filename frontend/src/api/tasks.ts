import { http, request } from '@/api/http'
import type { Page, Task, TaskPayload, TaskPriority, TaskStatus } from '@/types'

export interface TaskListParams {
  status?: TaskStatus
  priority?: TaskPriority
  assignee_id?: number
  keyword?: string
  tag_ids?: number[]
  due_from?: string
  due_to?: string
  sort_by?: 'created_at' | 'updated_at' | 'due_date' | 'priority'
  order?: 'asc' | 'desc'
  page?: number
  page_size?: number
}

export const tasksApi = {
  list(projectId: number, params: TaskListParams = {}): Promise<Page<Task>> {
    return request<Page<Task>>({
      method: 'GET',
      url: `/projects/${projectId}/tasks`,
      params,
    })
  },

  create(projectId: number, payload: TaskPayload): Promise<Task> {
    return request<Task>({
      method: 'POST',
      url: `/projects/${projectId}/tasks`,
      data: payload,
    })
  },

  get(taskId: number): Promise<Task> {
    return request<Task>({ method: 'GET', url: `/tasks/${taskId}` })
  },

  update(taskId: number, payload: Partial<TaskPayload>): Promise<Task> {
    return request<Task>({ method: 'PATCH', url: `/tasks/${taskId}`, data: payload })
  },

  async remove(taskId: number): Promise<void> {
    await http.delete(`/tasks/${taskId}`)
  },
}
