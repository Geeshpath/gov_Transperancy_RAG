import { useQuery } from "@tanstack/react-query";
import { getMetricsSummary } from "@/lib/api";

function StatCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="panel p-5">
      <p className="text-xs text-parchment-100/50 uppercase tracking-wide font-mono mb-2">{label}</p>
      <p className="text-2xl font-serif text-parchment-50">{value}</p>
      {sub && <p className="text-xs text-parchment-100/40 mt-1">{sub}</p>}
    </div>
  );
}

export function MetricsPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["metrics-summary"],
    queryFn: getMetricsSummary,
    refetchInterval: 15000,
  });

  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin px-8 py-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="font-serif text-2xl text-parchment-50 mb-1">Platform Metrics</h1>
        <p className="text-sm text-parchment-100/50 mb-6">
          Corpus size and retrieval/generation performance over the last 7 days.
        </p>

        {isLoading && <p className="text-sm text-parchment-100/40">Loading metrics…</p>}
        {isError && <p className="text-sm text-signal-red">Failed to load metrics.</p>}

        {data && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-6">
              <StatCard label="Total documents" value={data.corpus.total_documents.toLocaleString()} />
              <StatCard label="Indexed documents" value={data.corpus.indexed_documents.toLocaleString()} />
              <StatCard label="Queries (7d)" value={data.queries_last_7d.total.toLocaleString()} />
              <StatCard
                label="Cache hit rate"
                value={`${(data.queries_last_7d.cache_hit_rate * 100).toFixed(1)}%`}
              />
              <StatCard
                label="Low confidence rate"
                value={`${(data.queries_last_7d.low_confidence_rate * 100).toFixed(1)}%`}
                sub="Answers with no cited source"
              />
              <StatCard
                label="Avg total latency"
                value={data.queries_last_7d.avg_total_ms ? `${Math.round(data.queries_last_7d.avg_total_ms)}ms` : "—"}
              />
            </div>

            <div className="panel p-5">
              <p className="text-sm font-medium text-parchment-50 mb-4">Latency breakdown</p>
              <div className="space-y-3">
                <LatencyBar label="Retrieval" ms={data.queries_last_7d.avg_retrieval_ms} max={2000} />
                <LatencyBar label="Rerank" ms={data.queries_last_7d.avg_rerank_ms} max={2000} />
                <LatencyBar label="Generation" ms={data.queries_last_7d.avg_generation_ms} max={2000} />
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

function LatencyBar({ label, ms, max }: { label: string; ms: number | null; max: number }) {
  const pct = ms ? Math.min(100, (ms / max) * 100) : 0;
  return (
    <div>
      <div className="flex justify-between text-xs text-parchment-100/50 mb-1">
        <span>{label}</span>
        <span className="font-mono">{ms ? `${Math.round(ms)}ms` : "—"}</span>
      </div>
      <div className="h-1.5 bg-ink-800 rounded-full overflow-hidden">
        <div className="h-full bg-accent-500 rounded-full transition-all" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
