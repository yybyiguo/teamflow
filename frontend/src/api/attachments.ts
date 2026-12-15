import { http, request } from '@/api/http'
import type { Attachment } from '@/types'

export const attachmentsApi = {
  list(taskId: number): Promise<Attachment[]> {
    return request<Attachment[]>({
      method: 'GET',
      url: `/tasks/${taskId}/attachments`,
    })
  },

  upload(taskId: number, file: File): Promise<Attachment> {
    const form = new FormData()
    form.append('file', file)
    return request<Attachment>({
      method: 'POST',
      url: `/tasks/${taskId}/attachments`,
      data: form,
    })
  },

  async download(attachment: Attachment): Promise<void> {
    const response = await http.get(`/attachments/${attachment.id}/download`, {
      responseType: 'blob',
    })
    const url = URL.createObjectURL(response.data as Blob)
    const link = document.createElement('a')
    link.href = url
    link.download = attachment.file_name
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  },

  async remove(attachmentId: number): Promise<void> {
    await http.delete(`/attachments/${attachmentId}`)
  },
}
