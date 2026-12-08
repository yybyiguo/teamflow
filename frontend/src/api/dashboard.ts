import { request } from '@/api/http'
import type { ProjectsSummary, Task } from '@/types'

export const dashboardApi = {
  myTasks(): Promise<Task[]> {
    return request<Task[]>({ method: 'GET', url: '/dashboard/my-tasks' })
  },

  createdTasks(): Promise<Task[]> {
    return request<Task[]>({ method: 'GET', url: '/dashboard/created-tasks' })
  },

  projectsSummary(): Promise<ProjectsSummary> {
    return request<ProjectsSummary>({ method: 'GET', url: '/dashboard/projects-summary' })
  },
}
