
const focusRing =
  "rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card";

export const inlineLink = `text-primary underline underline-offset-2 hover:text-primary-hover ${focusRing}`;

export const accentLink = `text-sm font-medium text-primary underline-offset-2 transition-colors duration-150 hover:text-primary-hover hover:underline ${focusRing}`;

export const errorLink = `font-medium text-current underline underline-offset-2 ${focusRing}`;

export const quietLink = `text-sm text-muted-foreground transition-colors duration-150 hover:text-foreground ${focusRing}`;

export const iconTile =
  "flex size-12 items-center justify-center rounded-xl bg-primary-subtle text-primary [&_svg]:size-6";
