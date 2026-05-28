import type { Token, CompilationResult } from "@/components/OutputPanel";

/**
 * Sends the natural-language query to the Python Flask backend
 * and returns the compilation result (tokens, sql, queryPlan, rows, columns).
 */
export async function compileQuery(input: string): Promise<CompilationResult> {
  const response = await fetch("/api/compile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: input }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.error || "Compilation failed.");
  }

  return {
    tokens:     data.tokens     as Token[],
    sql:        data.sql        as string,
    queryPlan:  data.queryPlan  as string,
    columns:    data.columns    as string[],
    rows:       data.rows       as Record<string, unknown>[],
  };
}
