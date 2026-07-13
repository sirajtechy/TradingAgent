/** Parse JSON from CLI stdout (may include log lines before/after). */
export function parseCliJson<T = Record<string, unknown>>(raw: string): T {
  const text = raw.trim();
  if (!text) throw new Error("Empty CLI output");
  try {
    return JSON.parse(text) as T;
  } catch {
    const start = text.indexOf("{");
    const end = text.lastIndexOf("}");
    if (start >= 0 && end > start) {
      return JSON.parse(text.slice(start, end + 1)) as T;
    }
    throw new Error(`CLI output is not JSON: ${text.slice(0, 200)}`);
  }
}
