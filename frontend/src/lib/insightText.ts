import type { InsightSentence } from "./listingApi";

export type InsightSkill = { name: string; evidenced: boolean };

export type InsightSegment = { text: string; skill?: InsightSkill };

type SkillMatch = { start: number; end: number; skill: InsightSkill };

const WORD = String.raw`[\p{L}\p{N}_]`;
const MODEL = /claude-(haiku|sonnet|opus)-(\d+)-(\d+)/i;

function escapeRegExp(text: string) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

export function skillMatches(text: string, skills: InsightSkill[]) {
  const matches: SkillMatch[] = [];
  const longestFirst = [...skills].sort((a, b) => b.name.length - a.name.length);
  for (const skill of longestFirst) {
    const pattern = new RegExp(`(?<!${WORD})${escapeRegExp(skill.name)}(?!${WORD})`, "giu");
    for (const found of text.matchAll(pattern)) {
      const start = found.index;
      const end = start + found[0].length;
      if (matches.every((match) => end <= match.start || start >= match.end)) matches.push({ start, end, skill });
    }
  }
  return matches.sort((a, b) => a.start - b.start);
}

export function insightSegments(sentence: InsightSentence): InsightSegment[] {
  const skills = [
    ...sentence.evidenced_skills.map((name) => ({ name, evidenced: true })),
    ...sentence.not_evidenced_skills.map((name) => ({ name, evidenced: false })),
  ];
  const segments: InsightSegment[] = [];
  let at = 0;
  for (const match of skillMatches(sentence.text, skills)) {
    if (match.start > at) segments.push({ text: sentence.text.slice(at, match.start) });
    segments.push({ text: sentence.text.slice(match.start, match.end), skill: match.skill });
    at = match.end;
  }
  if (at < sentence.text.length) segments.push({ text: sentence.text.slice(at) });
  return segments;
}

export function modelName(modelId: string | null) {
  const found = modelId ? MODEL.exec(modelId) : null;
  if (!found) return modelId ?? "AI model";
  const family = found[1].charAt(0).toUpperCase() + found[1].slice(1).toLowerCase();
  return `Claude ${family} ${found[2]}.${found[3]}`;
}
