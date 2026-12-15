import { request } from '@/api/http'
import type { AppNotification, Page } from '@/types'

export interface NotificationListParams {
  unread?: boolean
  page?: number
  page_size?: number
}

export interface UnreadCount {
  count: number
}

export const notificationsApi = {
  list(params: NotificationListParams = {}): Promise<Page<AppNotification>> {
    return request<Page<AppNotification>>({
      method: 'GET',
      url: '/notifications',
      params,
    })
  },

  unreadCount(): Promise<UnreadCount> {
    return request<UnreadCount>({
      method: 'GET',
      url: '/notifications/unread-count',
    })
  },

  markRead(notificationId: number): Promise<AppNotification> {
    return request<AppNotification>({
      method: 'PATCH',
      url: `/notifications/${notificationId}/read`,
    })
  },

  markAllRead(): Promise<UnreadCount> {
    return request<UnreadCount>({
      method: 'POST',
      url: '/notifications/read-all',
    })
  },
}
