import type { MatchMethod } from "./skillGapApi";

export const MATCH_NOTES: Record<MatchMethod, string | null> = {
  lexical: null,
  implied: "Shown through a related tool in this line",
  semantic: "Close in meaning to this skill",
};
