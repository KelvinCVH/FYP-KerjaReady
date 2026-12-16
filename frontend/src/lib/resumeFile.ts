export const MAX_RESUME_BYTES = 5 * 1024 * 1024;

const NBSP = String.fromCharCode(160);

const sizeFormat = new Intl.NumberFormat("en-MY", { maximumFractionDigits: 1 });

export function validateResumeFile(file: File) {
  const isPdf = file.name.toLowerCase().endsWith(".pdf") && (file.type === "application/pdf" || file.type === "");
  if (!isPdf) return "This file isn’t a PDF. Choose a PDF file.";
  if (file.size > MAX_RESUME_BYTES) return `This PDF is over 5${NBSP}MB. Choose a smaller file.`;
  if (file.size === 0) return "This PDF is empty. Choose another file.";
  return null;
}

export function formatFileSize(bytes: number) {
  if (bytes < 1024 * 1024) return `${sizeFormat.format(Math.max(1, Math.round(bytes / 1024)))}${NBSP}KB`;
  return `${sizeFormat.format(bytes / (1024 * 1024))}${NBSP}MB`;
}
