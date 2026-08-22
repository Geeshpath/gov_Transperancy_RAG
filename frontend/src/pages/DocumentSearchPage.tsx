import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Search, FileText, ChevronLeft, ChevronRight } from "lucide-react";
import { searchDocuments } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  indexed: "text-signal-green",
  failed: "text-signal-red",
  pending: "text-signal-amber",
};

export function DocumentSearchPage() {
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [court, setCourt] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading, isError } = useQuery({
    queryKey: ["documents", submittedQuery, court, page],
    queryFn: () => searchDocuments({ q: submittedQuery || undefined, court: court || undefined, page, page_size: 20 }),
  });

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin px-8 py-8">
      <div className="max-w-5xl mx-auto">
        <h1 className="font-serif text-2xl text-parchment-50 mb-1">Document Search</h1>
        <p className="text-sm text-parchment-100/50 mb-6">
          Browse the indexed corpus directly by case name, citation, or court — independent
          of the Q&A assistant.
        </p>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            setSubmittedQuery(query);
          }}
          className="flex gap-2 mb-6"
        >
          <div className="flex-1 panel flex items-center gap-2 px-3 py-2">
            <Search className="w-4 h-4 text-parchment-100/40" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by case name or citation…"
              className="flex-1 bg-transparent outline-none text-sm text-parchment-50 placeholder:text-parchment-100/30"
            />
          </div>
          <input
            value={court}
            onChange={(e) => setCourt(e.target.value)}
            placeholder="Court slug (e.g. ca9)"
            className="panel px-3 py-2 text-sm bg-transparent outline-none w-48 placeholder:text-parchment-100/30"
          />
          <button
            type="submit"
            className="bg-accent-500 hover:bg-accent-600 text-white text-sm font-medium px-4 py-2 rounded-md transition-colors"
          >
            Search
          </button>
        </form>

        {isLoading && <p className="text-sm text-parchment-100/40">Loading documents…</p>}
        {isError && <p className="text-sm text-signal-red">Failed to load documents.</p>}

        {data && (
          <>
            <p className="text-xs text-parchment-100/40 mb-3 font-mono">
              {data.total} document{data.total === 1 ? "" : "s"} found
            </p>
            <div className="space-y-2">
              {data.results.map((doc) => (
                <Link
                  key={doc.id}
                  to={`/documents/${doc.id}`}
                  className="panel flex items-start gap-3 p-4 hover:border-accent-500/40 transition-colors"
                >
                  <FileText className="w-4 h-4 text-parchment-100/30 mt-0.5 shrink-0" />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-parchment-50 truncate">
                      {doc.case_name ?? "Untitled document"}
                    </p>
                    <p className="text-xs text-parchment-100/50 font-mono mt-1">
                      {[doc.court, doc.docket_number, doc.citation].filter(Boolean).join(" · ")}
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className={`text-xs font-mono ${STATUS_COLORS[doc.status] ?? "text-parchment-100/40"}`}>
                      {doc.status}
                    </p>
                    <p className="text-xs text-parchment-100/30 mt-1">
                      {doc.filed_date ? new Date(doc.filed_date).toLocaleDateString() : "—"}
                    </p>
                  </div>
                </Link>
              ))}
            </div>

            {data.results.length === 0 && (
              <p className="text-sm text-parchment-100/40 py-8 text-center">No documents match your search.</p>
            )}

            <div className="flex items-center justify-between mt-6">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page <= 1}
                className="flex items-center gap-1 text-xs text-parchment-100/50 hover:text-parchment-50 disabled:opacity-30"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Previous
              </button>
              <span className="text-xs text-parchment-100/40 font-mono">
                Page {page} of {totalPages}
              </span>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page >= totalPages}
                className="flex items-center gap-1 text-xs text-parchment-100/50 hover:text-parchment-50 disabled:opacity-30"
              >
                Next <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
