import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { UploadCloud, Loader2 } from "lucide-react";
import { listIngestionJobs, startIngestionJob } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  completed: "text-signal-green",
  completed_with_errors: "text-signal-amber",
  failed: "text-signal-red",
  running: "text-accent-500",
  queued: "text-parchment-100/50",
};

export function AdminIngestionPage() {
  const [court, setCourt] = useState("");
  const [query, setQuery] = useState("");
  const [maxResults, setMaxResults] = useState(50);
  const queryClient = useQueryClient();

  const { data: jobs, isLoading } = useQuery({
    queryKey: ["ingestion-jobs"],
    queryFn: listIngestionJobs,
    refetchInterval: 5000,
  });

  const mutation = useMutation({
    mutationFn: startIngestionJob,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["ingestion-jobs"] }),
  });

  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin px-8 py-8">
      <div className="max-w-3xl mx-auto">
        <h1 className="font-serif text-2xl text-parchment-50 mb-1">Admin Ingestion Pipeline</h1>
        <p className="text-sm text-parchment-100/50 mb-6">
          Pull new federal court opinions from CourtListener into the corpus. Requires an
          admin account.
        </p>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            mutation.mutate({ court: court || undefined, query: query || undefined, max_results: maxResults });
          }}
          className="panel p-5 space-y-4 mb-8"
        >
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-parchment-100/50 block mb-1">Court slug</label>
              <input
                value={court}
                onChange={(e) => setCourt(e.target.value)}
                placeholder="e.g. ca9"
                className="w-full bg-ink-800 border border-ink-700 rounded-md px-3 py-2 text-sm outline-none focus:border-accent-500/50"
              />
            </div>
            <div>
              <label className="text-xs text-parchment-100/50 block mb-1">Max results</label>
              <input
                type="number"
                value={maxResults}
                onChange={(e) => setMaxResults(Number(e.target.value))}
                min={1}
                max={500}
                className="w-full bg-ink-800 border border-ink-700 rounded-md px-3 py-2 text-sm outline-none focus:border-accent-500/50"
              />
            </div>
          </div>
          <div>
            <label className="text-xs text-parchment-100/50 block mb-1">Search query (optional)</label>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. qualified immunity"
              className="w-full bg-ink-800 border border-ink-700 rounded-md px-3 py-2 text-sm outline-none focus:border-accent-500/50"
            />
          </div>
          <button
            type="submit"
            disabled={mutation.isPending}
            className="flex items-center gap-2 bg-accent-500 hover:bg-accent-600 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-md transition-colors"
          >
            {mutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <UploadCloud className="w-4 h-4" />}
            Start ingestion job
          </button>
          {mutation.isError && (
            <p className="text-xs text-signal-red">
              Failed to start job — you may need to log in as an admin.
            </p>
          )}
        </form>

        <h2 className="text-sm font-medium text-parchment-100/70 mb-3">Recent jobs</h2>
        {isLoading && <p className="text-sm text-parchment-100/40">Loading jobs…</p>}
        <div className="space-y-2">
          {jobs?.map((job) => (
            <div key={job.id} className="panel p-4 flex items-center justify-between">
              <div>
                <p className="text-sm text-parchment-50 font-mono">{job.source}</p>
                <p className="text-xs text-parchment-100/40 mt-1">
                  {new Date(job.created_at).toLocaleString()}
                </p>
              </div>
              <div className="text-right">
                <p className={`text-xs font-mono font-medium ${STATUS_COLORS[job.status] ?? ""}`}>
                  {job.status}
                </p>
                <p className="text-xs text-parchment-100/40 mt-1">
                  {job.documents_ingested}/{job.documents_found} ingested
                  {job.documents_failed > 0 && `, ${job.documents_failed} failed`}
                </p>
              </div>
            </div>
          ))}
          {jobs?.length === 0 && (
            <p className="text-sm text-parchment-100/40 py-6 text-center">No ingestion jobs yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
