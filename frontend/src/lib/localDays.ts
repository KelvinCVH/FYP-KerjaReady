
function dayKey(date: Date) {
  return `${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}`;
}

export function lastLocalDays(count: number, today: Date) {
  return Array.from(
    { length: count },
    (_, index) => new Date(today.getFullYear(), today.getMonth(), today.getDate() - (count - 1) + index),
  );
}

export function countPerDay(timestamps: string[], days: Date[]) {
  const counts = new Map<string, number>();
  for (const timestamp of timestamps) {
    const key = dayKey(new Date(timestamp));
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return days.map((day) => counts.get(dayKey(day)) ?? 0);
}

export function countInLastDays(timestamps: string[], days: number, today: Date) {
  return countPerDay(timestamps, lastLocalDays(days, today)).reduce((sum, count) => sum + count, 0);
}
