import { ChevronDown, Database, Loader2, Link2, Hash } from "lucide-react";
import { useState, useEffect } from "react";

interface ForeignKey {
  ref_table: string;
  ref_col:   string;
}

interface TableInfo {
  name:        string;
  columns:     string[];
  rowCount?:   number;
  foreignKeys?: Record<string, ForeignKey>;
}

// ── Example JOIN queries shown at the bottom ──────────────────────────────────
const JOIN_EXAMPLES = [
  {
    label: "students → orders",
    query: "show students join orders on students.id = orders.customer_id",
  },
  {
    label: "employees ← salary filter",
    query: "get name salary from employees where salary >= 75000",
  },
  {
    label: "orders grouped by status",
    query: "count orders grouped by status",
  },
  {
    label: "customers → orders",
    query: "show customers join orders on customers.id = orders.customer_id",
  },
];

const SchemaViewer = () => {
  const [open, setOpen]       = useState(false);
  const [schema, setSchema]   = useState<TableInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState<string | null>(null);

  // Fetch schema from the backend when first expanded
  useEffect(() => {
    if (!open || schema.length > 0) return;
    setLoading(true);
    fetch("/api/schema")
      .then((r) => r.json())
      .then((data) => {
        if (data.tables) setSchema(data.tables);
        else setError("Could not load schema.");
      })
      .catch(() => setError("Backend unavailable — showing default schema."))
      .finally(() => setLoading(false));
  }, [open]);

  // Fallback to hardcoded schema when backend is unreachable
  const displaySchema: TableInfo[] =
    schema.length > 0
      ? schema
      : [
          { name: "students",    columns: ["id", "name", "age", "marks", "department", "email"] },
          { name: "employees",   columns: ["id", "name", "salary", "department_id", "hire_date", "email", "manager_id"] },
          { name: "departments", columns: ["id", "name", "location", "budget", "head_count"] },
          { name: "orders",      columns: ["id", "customer_id", "amount", "status", "created_at", "product_id"] },
          { name: "customers",   columns: ["id", "name", "email", "city", "age"] },
          { name: "products",    columns: ["id", "name", "price", "category", "stock"] },
        ];

  return (
    <div className="border-t border-border bg-card">
      {/* Header toggle */}
      <button
        onClick={() => setOpen(!open)}
        className="mx-auto flex w-full max-w-7xl items-center gap-2 px-4 py-3 text-sm font-semibold text-foreground sm:px-6"
      >
        <Database size={16} className="text-muted-foreground" />
        Database Schema
        {loading && <Loader2 size={14} className="ml-1 animate-spin text-muted-foreground" />}
        <ChevronDown
          size={16}
          className={`ml-auto text-muted-foreground transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>

      {open && (
        <div className="mx-auto max-w-7xl px-4 pb-6 sm:px-6">
          {error && (
            <p className="mb-3 text-xs text-destructive">{error}</p>
          )}

          {/* Tables grid */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {displaySchema.map((table) => (
              <div
                key={table.name}
                className="rounded-lg border border-border p-3 shadow-card"
              >
                {/* Table header */}
                <div className="mb-2 flex items-center justify-between">
                  <h4 className="text-sm font-semibold text-foreground">
                    {table.name}
                  </h4>
                  {table.rowCount !== undefined && (
                    <span className="flex items-center gap-1 rounded-full bg-secondary px-2 py-0.5 text-xs text-muted-foreground">
                      <Hash size={10} />
                      {table.rowCount} rows
                    </span>
                  )}
                </div>

                {/* Columns */}
                <div className="flex flex-wrap gap-1.5">
                  {table.columns.map((col) => {
                    const fk = table.foreignKeys?.[col];
                    return (
                      <span
                        key={col}
                        title={fk ? `→ ${fk.ref_table}.${fk.ref_col}` : undefined}
                        className={`flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium
                          ${fk
                            ? "bg-primary/10 text-primary"
                            : "bg-secondary text-secondary-foreground"
                          }`}
                      >
                        {fk && <Link2 size={9} />}
                        {col}
                      </span>
                    );
                  })}
                </div>

                {/* Foreign key legend */}
                {table.foreignKeys && Object.keys(table.foreignKeys).length > 0 && (
                  <div className="mt-2 space-y-0.5">
                    {Object.entries(table.foreignKeys).map(([col, ref]) => (
                      <p key={col} className="text-[10px] text-muted-foreground flex items-center gap-1">
                        <Link2 size={8} className="text-primary" />
                        <span className="font-mono">{col}</span>
                        {" → "}
                        <span className="font-mono">{ref.ref_table}.{ref.ref_col}</span>
                      </p>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* JOIN example queries */}
          <div className="mt-4 rounded-lg border border-border p-4">
            <h5 className="mb-2 flex items-center gap-2 text-xs font-semibold text-foreground uppercase tracking-wide">
              <Link2 size={12} className="text-primary" />
              Example JOIN &amp; Fetch Queries
            </h5>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {JOIN_EXAMPLES.map((ex) => (
                <div key={ex.label} className="rounded-md bg-secondary/50 px-3 py-2">
                  <p className="mb-1 text-[10px] font-medium text-muted-foreground uppercase tracking-wide">
                    {ex.label}
                  </p>
                  <code className="text-xs text-foreground font-mono break-all">
                    {ex.query}
                  </code>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SchemaViewer;
