import { useState } from "react";
import Navbar from "@/components/Navbar";
import InputPanel from "@/components/InputPanel";
import OutputPanel from "@/components/OutputPanel";
import SchemaViewer from "@/components/SchemaViewer";
import { compileQuery } from "@/lib/compiler";
import type { CompilationResult } from "@/components/OutputPanel";

const Index = () => {
  const [query, setQuery]   = useState("");
  const [result, setResult] = useState<CompilationResult | null>(null);
  const [error, setError]   = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleCompile = async () => {
    try {
      setError(null);
      setLoading(true);
      const compiled = await compileQuery(query);
      setResult(compiled);
    } catch (e: any) {
      setError(e.message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-lg border border-border bg-card p-5 shadow-card">
            <InputPanel
              query={query}
              setQuery={setQuery}
              onCompile={handleCompile}
              loading={loading}
              error={error}
              clearError={() => setError(null)}
            />
          </div>

          <div className="min-h-[300px]">
            <OutputPanel result={result} loading={loading} />
          </div>
        </div>
      </main>

      <SchemaViewer />
    </div>
  );
};

export default Index;
