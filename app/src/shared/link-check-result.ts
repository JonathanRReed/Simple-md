export const MAX_LINK_CHECK_CHARS = 256 * 1024;
export const MAX_LINK_CHECK_TARGETS = 200;
export const MAX_LINK_CHECK_URL = 8192;

export interface BrokenLocalLink {
  line: number;
  target: string;
  kind: "target" | "fragment";
}

export interface LinkCheckResult {
  issues: BrokenLocalLink[];
  incomplete: boolean;
}

export function isLinkCheckResult(value: unknown): value is LinkCheckResult {
  return !!value && typeof value === "object" && "incomplete" in value && typeof value.incomplete === "boolean" &&
    "issues" in value && Array.isArray(value.issues) && value.issues.length <= MAX_LINK_CHECK_TARGETS &&
    value.issues.every((issue: BrokenLocalLink) => issue && Number.isSafeInteger(issue.line) && issue.line > 0 &&
      typeof issue.target === "string" && issue.target.length <= MAX_LINK_CHECK_URL && (issue.kind === "target" || issue.kind === "fragment"));
}
