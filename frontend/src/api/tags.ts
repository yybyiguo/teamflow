import { http, request } from '@/api/http'
import type { Tag, TagPayload } from '@/types'

export const tagsApi = {
  list(projectId: number): Promise<Tag[]> {
    return request<Tag[]>({ method: 'GET', url: `/projects/${projectId}/tags` })
  },

  create(projectId: number, payload: TagPayload): Promise<Tag> {
    return request<Tag>({
      method: 'POST',
      url: `/projects/${projectId}/tags`,
      data: payload,
    })
  },

  update(tagId: number, payload: Partial<TagPayload>): Promise<Tag> {
    return request<Tag>({
      method: 'PATCH',
      url: `/tags/${tagId}`,
      data: payload,
    })
  },

  async remove(tagId: number): Promise<void> {
    await http.delete(`/tags/${tagId}`)
  },
}
