import { http, request } from '@/api/http'
import type {
  MemberPayload,
  Page,
  Project,
  ProjectMember,
  ProjectPayload,
  ProjectStatus,
  ProjectUpdatePayload,
} from '@/types'

export interface ProjectListParams {
  page?: number
  page_size?: number
  status?: ProjectStatus
}

export const projectsApi = {
  list(params: ProjectListParams = {}): Promise<Page<Project>> {
    return request<Page<Project>>({ method: 'GET', url: '/projects', params })
  },

  get(projectId: number): Promise<Project> {
    return request<Project>({ method: 'GET', url: `/projects/${projectId}` })
  },

  create(payload: ProjectPayload): Promise<Project> {
    return request<Project>({ method: 'POST', url: '/projects', data: payload })
  },

  update(projectId: number, payload: ProjectUpdatePayload): Promise<Project> {
    return request<Project>({ method: 'PATCH', url: `/projects/${projectId}`, data: payload })
  },

  archive(projectId: number): Promise<Project> {
    return request<Project>({ method: 'POST', url: `/projects/${projectId}/archive` })
  },

  unarchive(projectId: number): Promise<Project> {
    return request<Project>({ method: 'POST', url: `/projects/${projectId}/unarchive` })
  },

  listMembers(projectId: number): Promise<ProjectMember[]> {
    return request<ProjectMember[]>({
      method: 'GET',
      url: `/projects/${projectId}/members`,
    })
  },

  addMember(projectId: number, payload: MemberPayload): Promise<ProjectMember> {
    return request<ProjectMember>({
      method: 'POST',
      url: `/projects/${projectId}/members`,
      data: payload,
    })
  },

  async removeMember(projectId: number, userId: number): Promise<void> {
    await http.delete(`/projects/${projectId}/members/${userId}`)
  },
}
