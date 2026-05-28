import { ArrowRight, X, Link2 } from "lucide-react";

const EXAMPLES = [
  { label: "Show all students where marks > 80",                                 join: false },
  { label: "Get name salary from employees where salary >= 75000",               join: false },
  { label: "Count orders grouped by status",                                     join: false },
  { label: "show students join orders on students.id = orders.customer_id",      join: true  },
  { label: "show customers join orders on customers.id = orders.customer_id",    join: true  },
];

interface InputPanelProps {
  query: string;
  setQuery: (q: string) => void;
  onCompile: () => void;
  loading: boolean;
  error: string | null;
  clearError: () => void;
}

const InputPanel = ({ query, setQuery, onCompile, loading, error, clearError }: InputPanelProps) => {
  return (
    <div className="flex flex-col gap-4">
      <label className="text-sm font-medium text-foreground">
        Enter your query in English
      </label>
      <textarea
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        rows={5}
        placeholder='e.g. Show me all students where marks are greater than 80'
        className="w-full resize-none rounded-lg border border-input bg-card px-4 py-3 font-sans text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
      />

      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((ex) => (
          <button
            key={ex.label}
            onClick={() => setQuery(ex.label)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-colors hover:bg-accent
              ${ex.join
                ? "border-primary/30 bg-primary/10 text-primary hover:bg-primary/20"
                : "border-border bg-secondary text-secondary-foreground"
              }`}
          >
            {ex.join && <Link2 size={10} />}
            {ex.label}
          </button>
        ))}
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={onCompile}
          disabled={loading || !query.trim()}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-2.5 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
        >
          Compile <ArrowRight size={16} />
        </button>
        <button
          onClick={() => setQuery("")}
          className="rounded-lg border border-border px-4 py-2.5 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
        >
          Clear
        </button>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <span className="flex-1">{error}</span>
          <button onClick={clearError} className="shrink-0 text-destructive hover:opacity-70">
            <X size={16} />
          </button>
        </div>
      )}
    </div>
  );
};

export default InputPanel;
