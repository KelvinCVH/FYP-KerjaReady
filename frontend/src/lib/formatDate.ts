const dateFormat = new Intl.DateTimeFormat("en-MY", { day: "numeric", month: "short", year: "numeric" });

const monthFormat = new Intl.DateTimeFormat("en-MY", { month: "short", year: "numeric", timeZone: "UTC" });

const dayMonthFormat = new Intl.DateTimeFormat("en-MY", { day: "numeric", month: "short" });
const calendarDateFormat = new Intl.DateTimeFormat("en-MY", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

export function formatDate(iso: string) {
  return dateFormat.format(new Date(iso));
}

export function formatMonth(isoDate: string) {
  return monthFormat.format(new Date(isoDate));
}

export function formatDayMonth(value: string | Date) {
  return dayMonthFormat.format(new Date(value));
}

export function formatCalendarDate(isoDate: string) {
  return calendarDateFormat.format(new Date(isoDate));
}
