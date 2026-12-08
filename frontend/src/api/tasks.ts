import { http } from '@/api/http'
import type { Task, TaskPayload, TaskPriority, TaskStatus } from '@/types'

export interface TaskListParams {
  status?: TaskStatus
  priority?: TaskPriority
  assignee_id?: string
  search?: string
}

export const tasksApi = {
  async list(projectId: string, params: TaskListParams = {}): Promise<Task[]> {
    const { data } = await http.get<Task[]>(`/projects/${projectId}/tasks`, { params })
    return data
  },

  async create(projectId: string, payload: TaskPayload): Promise<Task> {
    const { data } = await http.post<Task>(`/projects/${projectId}/tasks`, payload)
    return data
  },

  async update(projectId: string, taskId: string, payload: Partial<TaskPayload>): Promise<Task> {
    const { data } = await http.patch<Task>(`/projects/${projectId}/tasks/${taskId}`, payload)
    return data
  },

  async remove(projectId: string, taskId: string): Promise<void> {
    await http.delete(`/projects/${projectId}/tasks/${taskId}`)
  },

  async mine(status?: TaskStatus): Promise<Task[]> {
    const { data } = await http.get<Task[]>('/tasks/mine', {
      params: status ? { status } : undefined,
    })
    return data
  },
}
