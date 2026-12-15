/** AE9 (#355): where a person's name or face leads: their page, or You for the reader. */
export function personPath(profileId: string, readerId: string | null | undefined): string {
  return profileId === readerId ? '/you' : `/people/${profileId}`
}

/** "Mark", "Mark and Sam", "Mark, Sam and Alex". */
export function listNames(names: string[]): string {
  if (names.length <= 1) return names[0] ?? ''
  return `${names.slice(0, -1).join(', ')} and ${names[names.length - 1] ?? ''}`
}
