export function getDisplayName(user: { name?: string; email: string }): string {
  const savedName = user.name?.trim()
  if (savedName) return savedName
  return user.email
    .split('@')[0]
    .replace(/[._-]+/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export const userPreferenceKey = (userId: string, key: string) => `pka:${userId}:${key}`
