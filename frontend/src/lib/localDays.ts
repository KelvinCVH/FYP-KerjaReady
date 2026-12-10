// Days are the browser's local calendar days, so an application sent at 1 am counts on the day the user saw.

// A local day as a key, such as "2026-12-9" for 9 December
function dayKey(date: Date) {
  return `${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}`;
}

// The last `count` days, oldest first, ending with today
export function lastLocalDays(count: number, today: Date) {
  return Array.from(
    { length: count },
    (_, index) => new Date(today.getFullYear(), today.getMonth(), today.getDate() - (count - 1) + index),
  );
}

// How many of the ISO 8601 timestamps fall on each day
export function countPerDay(timestamps: string[], days: Date[]) {
  const counts = new Map<string, number>();
  for (const timestamp of timestamps) {
    const key = dayKey(new Date(timestamp));
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return days.map((day) => counts.get(dayKey(day)) ?? 0);
}

// How many of the ISO 8601 timestamps fall in the last `days` days, today included
export function countInLastDays(timestamps: string[], days: number, today: Date) {
  return countPerDay(timestamps, lastLocalDays(days, today)).reduce((sum, count) => sum + count, 0);
}
