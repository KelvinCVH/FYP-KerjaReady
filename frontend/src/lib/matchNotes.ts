import type { MatchMethod } from "./skillGapApi";

// Said under the resume line when the skill isn't named in it word for word
export const MATCH_NOTES: Record<MatchMethod, string | null> = {
  lexical: null,
  implied: "Shown through a related tool in this line",
  semantic: "Close in meaning to this skill",
};
