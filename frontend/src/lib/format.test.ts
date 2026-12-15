import { describe, expect, it } from 'vitest'

import {
  dueMeta,
  firstName,
  formatDate,
  formatFileSize,
  initials,
  progressPercent,
} from './format'

function isoDaysFromToday(days: number): string {
  const date = new Date()
  date.setDate(date.getDate() + days)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

describe('format helpers', () => {
  it('formats dates and handles empty values', () => {
    expect(formatDate(null)).toBe('未设置')
    expect(formatDate('not-a-date')).toBe('未设置')
    expect(formatDate('2026-12-08')).toContain('12')
    expect(formatDate('2026-12-08')).toContain('8')
  })

  it('calculates due labels relative to today', () => {
    expect(dueMeta(null)).toEqual({ label: '无截止日期', tone: 'muted' })
    expect(dueMeta(isoDaysFromToday(0))).toEqual({ label: '今天到期', tone: 'danger' })
    expect(dueMeta(isoDaysFromToday(-2)).tone).toBe('danger')
    expect(dueMeta(isoDaysFromToday(2)).tone).toBe('warning')
    expect(dueMeta(isoDaysFromToday(8)).tone).toBe('muted')
    expect(dueMeta(isoDaysFromToday(-2), 'done').tone).toBe('muted')
  })

  it('derives initials for latin and chinese names', () => {
    expect(initials('Ada Lovelace')).toBe('AL')
    expect(initials('林小满')).toBe('林小')
    expect(initials('  ')).toBe('?')
  })

  it('uses the given name for greetings', () => {
    expect(firstName('林小满')).toBe('小满')
    expect(firstName('Ada Lovelace')).toBe('Ada')
    expect(firstName('')).toBe('朋友')
  })

  it('clamps progress percentages', () => {
    expect(progressPercent(5, 10)).toBe(50)
    expect(progressPercent(0, 0)).toBe(0)
    expect(progressPercent(3, 2)).toBe(100)
  })

  it('formats attachment sizes', () => {
    expect(formatFileSize(0)).toBe('0 B')
    expect(formatFileSize(512)).toBe('512 B')
    expect(formatFileSize(2048)).toBe('2.0 KB')
    expect(formatFileSize(10 * 1024 * 1024)).toBe('10 MB')
  })
})
