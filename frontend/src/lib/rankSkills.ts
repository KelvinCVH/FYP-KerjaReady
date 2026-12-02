import type { Skill } from "./listingApi";

export const MAX_SKILL_RESULTS = 8;

function matchRank(name: string, query: string) {
  const lower = name.toLowerCase();
  if (lower.startsWith(query)) return 0;
  if (lower.split(/[\s/-]+/).some((word) => word.startsWith(query))) return 1;
  if (lower.includes(query)) return 2;
  return null;
}

export function rankSkills(skills: Skill[], query: string, chosenIds: Set<number>) {
  const search = query.trim().toLowerCase();
  if (!search) return [];
  return skills
    .filter((skill) => !chosenIds.has(skill.skill_id))
    .map((skill) => ({ skill, rank: matchRank(skill.name, search) }))
    .filter((item): item is { skill: Skill; rank: number } => item.rank !== null)
    .sort((a, b) => a.rank - b.rank || a.skill.name.localeCompare(b.skill.name, "en-MY"))
    .slice(0, MAX_SKILL_RESULTS)
    .map((item) => item.skill);
}
