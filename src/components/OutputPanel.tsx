import { ChevronDown, Copy, Check, Loader2, Table2, Link2 } from "lucide-react";
import { useState } from "react";

interface Token {
  type: "KEYWORD" | "IDENTIFIER" | "OPERATOR" | "LITERAL";
  value: string;
}

interface CompilationResult {
  tokens:    Token[];
  sql:       string;
  queryPlan: string;
  columns:   string[];
  rows:      Record<string, unknown>[];
}

const TOKEN_COLORS: Record<Token["type"], string> = {
  KEYWORD:    "bg-token-keyword/15 text-token-keyword",
  IDENTIFIER: "bg-token-identifier/15 text-token-identifier",
  OPERATOR:   "bg-token-operator/15 text-token-operator",
  LITERAL:    "bg-token-literal/15 text-token-literal",
};

const CollapsibleCard = ({
  title,
  badge,
  defaultOpen = true,
  children,
}: {
  title: string;
  badge?: string;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) => {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="rounded-lg border border-border bg-card shadow-card">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between px-4 py-3 text-sm font-semibold text-foreground"
      >
        <span className="flex items-center gap-2">
          {title}
          {badge && (
            <span className="rounded-full bg-primary/15 px-2 py-0.5 text-xs font-medium text-primary">
              {badge}
            </span>
          )}
        </span>
        <ChevronDown
          size={16}
          className={`text-muted-foreground transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && <div className="border-t border-border px-4 py-3">{children}</div>}
    </div>
  );
};

// ── Results Table ──────────────────────────────────────────────────────────────
const ResultsTable = ({
  columns,
  rows,
}: {
  columns: string[];
  rows: Record<string, unknown>[];
}) => {
  if (!rows || rows.length === 0) {
    return (
      <p className="text-sm text-muted-foreground italic">No rows matched.</p>
    );
  }

  // Detect JOIN columns (contain a dot like "orders.id")
  const isJoinCol = (col: string) => col.includes(".");

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className="w-full text-xs">
        <thead className="bg-secondary/60">
          <tr>
            {columns.map((col) => (
              <th
                key={col}
                className="whitespace-nowrap px-3 py-2 text-left font-semibold text-foreground"
              >
                <span className="flex items-center gap-1">
                  {isJoinCol(col) && (
                    <Link2 size={10} className="text-primary shrink-0" />
                  )}
                  {col}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr
              key={i}
              className={
                i % 2 === 0 ? "bg-background" : "bg-secondary/20"
              }
            >
              {columns.map((col) => {
                const val = row[col];
                return (
                  <td
                    key={col}
                    className="whitespace-nowrap px-3 py-2 text-muted-foreground"
                  >
                    {val === null || val === undefined ? (
                      <span className="italic opacity-40">null</span>
                    ) : typeof val === "number" ? (
                      <span className="font-mono text-token-literal">{String(val)}</span>
                    ) : (
                      String(val)
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

// ── Main panel ────────────────────────────────────────────────────────────────
const OutputPanel = ({
  result,
  loading,
}: {
  result: CompilationResult | null;
  loading?: boolean;
}) => {
  const [copied, setCopied] = useState(false);

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center rounded-lg border border-dashed border-border p-8 text-sm text-muted-foreground gap-2">
        <Loader2 size={18} className="animate-spin" />
        Compiling…
      </div>
    );
  }

  if (!result) {
    return (
      <div className="flex h-full items-center justify-center rounded-lg border border-dashed border-border p-8 text-sm text-muted-foreground">
        Compile a query to see results here
      </div>
    );
  }

  const handleCopy = async () => {
    await navigator.clipboard.writeText(result.sql);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const rowCount   = result.rows?.length ?? 0;
  const isJoin     = result.sql?.toUpperCase().includes("JOIN");

  return (
    <div className="flex flex-col gap-3">
      {/* Token Stream */}
      <CollapsibleCard title="Token Stream">
        <div className="flex flex-wrap gap-2">
          {result.tokens.map((t, i) => (
            <span
              key={i}
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${TOKEN_COLORS[t.type]}`}
            >
              <span className="opacity-60">{t.type}</span>
              {t.value}
            </span>
          ))}
        </div>
      </CollapsibleCard>

      {/* Generated SQL */}
      <CollapsibleCard title="Generated SQL" badge={isJoin ? "JOIN" : undefined}>
        <div className="relative">
          <button
            onClick={handleCopy}
            className="absolute right-2 top-2 rounded-md p-1.5 text-code-foreground/60 transition-colors hover:text-code-foreground"
            aria-label="Copy SQL"
          >
            {copied ? <Check size={14} /> : <Copy size={14} />}
          </button>
          <pre className="overflow-x-auto rounded-lg bg-code-bg px-4 py-3 font-mono text-sm text-code-foreground">
            {result.sql}
          </pre>
        </div>
      </CollapsibleCard>

      {/* Logical Query Plan */}
      <CollapsibleCard title="Logical Query Plan">
        <pre className="font-mono text-sm text-foreground leading-relaxed">
          {result.queryPlan}
        </pre>
      </CollapsibleCard>

      {/* ── Data Results Table ─────────────────────────────────────────────── */}
      <CollapsibleCard
        title="Query Results"
        badge={rowCount > 0 ? `${rowCount} row${rowCount !== 1 ? "s" : ""}` : "0 rows"}
      >
        {result.columns && result.columns.length > 0 ? (
          <div className="flex flex-col gap-2">
            {isJoin && (
              <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <Link2 size={11} className="text-primary" />
                JOIN result — columns prefixed with a table name come from the joined table.
              </p>
            )}
            <ResultsTable columns={result.columns} rows={result.rows} />
          </div>
        ) : (
          <p className="text-sm text-muted-foreground italic">
            No data returned.
          </p>
        )}
      </CollapsibleCard>
    </div>
  );
};

export default OutputPanel;
export type { CompilationResult, Token };
