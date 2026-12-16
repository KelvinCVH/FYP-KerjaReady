const WEB_LINK = /^https?:\/\//i;

export function toWorkLink(raw: string): { display: string; href: string | null } {
  const value = raw.trim();
  const isWebLink = WEB_LINK.test(value);
  return { display: value.replace(WEB_LINK, ""), href: isWebLink ? value : null };
}
