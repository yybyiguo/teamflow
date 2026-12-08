import { http } from '@/api/http'
import type {
  MemberPayload,
  Page,
  Project,
  ProjectDetail,
  ProjectPayload,
  ProjectRole,
  ProjectStatus,
  ProjectUpdatePayload,
} from '@/types'

export interface ProjectListParams {
  page?: number
  page_size?: number
  search?: string
  status?: ProjectStatus
}

export const projectsApi = {
  async list(params: ProjectListParams = {}): Promise<Page<Project>> {
    const { data } = await http.get<Page<Project>>('/projects', { params })
    return data
  },

  async get(projectId: string): Promise<ProjectDetail> {
    const { data } = await http.get<ProjectDetail>(`/projects/${projectId}`)
    return data
  },

  async create(payload: ProjectPayload): Promise<Project> {
    const { data } = await http.post<Project>('/projects', payload)
    return data
  },

  async update(projectId: string, payload: ProjectUpdatePayload): Promise<ProjectDetail> {
    const { data } = await http.patch<ProjectDetail>(`/projects/${projectId}`, payload)
    return data
  },

  async remove(projectId: string): Promise<void> {
    await http.delete(`/projects/${projectId}`)
  },

  async addMember(projectId: string, payload: MemberPayload): Promise<void> {
    await http.post(`/projects/${projectId}/members`, payload)
  },

  async changeMemberRole(projectId: string, userId: string, role: ProjectRole): Promise<void> {
    await http.patch(`/projects/${projectId}/members/${userId}`, { role })
  },

  async removeMember(projectId: string, userId: string): Promise<void> {
    await http.delete(`/projects/${projectId}/members/${userId}`)
  },
}
