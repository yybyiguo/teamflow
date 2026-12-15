import { http, request } from '@/api/http'
import type { Page, TaskActivity, TaskComment } from '@/types'

export const commentsApi = {
  list(taskId: number, pageSize = 100): Promise<Page<TaskComment>> {
    return request<Page<TaskComment>>({
      method: 'GET',
      url: `/tasks/${taskId}/comments`,
      params: { page_size: pageSize },
    })
  },

  create(taskId: number, body: string): Promise<TaskComment> {
    return request<TaskComment>({
      method: 'POST',
      url: `/tasks/${taskId}/comments`,
      data: { body },
    })
  },

  async remove(commentId: number): Promise<void> {
    await http.delete(`/comments/${commentId}`)
  },

  activities(taskId: number, pageSize = 50): Promise<Page<TaskActivity>> {
    return request<Page<TaskActivity>>({
      method: 'GET',
      url: `/tasks/${taskId}/activities`,
      params: { page_size: pageSize },
    })
  },
}
