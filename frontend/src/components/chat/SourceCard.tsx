import { useState } from "react";
import { ExternalLink, ChevronDown, ChevronUp, CheckCircle2 } from "lucide-react";
import clsx from "clsx";
import type { SourceCitation } from "@/types/api";

export function SourceCard({ source }: { source: SourceCitation }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      className={clsx(
        "panel p-3 transition-colors",
        source.was_cited_by_model ? "border-accent-500/40" : "border-ink-700",
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2 min-w-0">
          <span className="citation-chip shrink-0 mt-0.5">{source.index}</span>
          <div className="min-w-0">
            <p className="text-sm font-medium text-parchment-50 truncate">
              {source.case_name ?? "Unknown case"}
            </p>
            <p className="text-xs text-parchment-100/50 font-mono mt-0.5">
              {[source.court, source.citation].filter(Boolean).join(" · ")}
            </p>
          </div>
        </div>
        {source.was_cited_by_model && (
          <span
            title="Cited in the model's answer"
            className="flex items-center gap-1 text-[11px] text-signal-green shrink-0"
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            cited
          </span>
        )}
      </div>

      {source.section_heading && (
        <p className="mt-2 text-[11px] uppercase tracking-wide text-parchment-100/40 font-mono">
          {source.section_heading}
        </p>
      )}

      <p
        className={clsx(
          "mt-1.5 text-sm text-parchment-100/80 leading-relaxed",
          !expanded && "line-clamp-3",
        )}
      >
        {source.excerpt}
      </p>

      <div className="mt-2 flex items-center justify-between">
        <button
          onClick={() => setExpanded((e) => !e)}
          className="flex items-center gap-1 text-xs text-accent-500 hover:text-accent-600"
        >
          {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          {expanded ? "Show less" : "Show more"}
        </button>

        <div className="flex items-center gap-2">
          <ScorePill label="vec" value={source.vector_score} />
          <ScorePill label="bm25" value={source.bm25_score} />
          <ScorePill label="rerank" value={source.rerank_score} />
          {source.source_url && (
            <a
              href={source.source_url}
              target="_blank"
              rel="noreferrer"
              className="text-parchment-100/40 hover:text-accent-500"
              title="View original document"
            >
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
        </div>
      </div>
    </div>
  );
}

function ScorePill({ label, value }: { label: string; value: number | null }) {
  if (value === null || value === undefined) return null;
  return (
    <span className="text-[10px] font-mono text-parchment-100/40" title={`${label} score`}>
      {label} {value.toFixed(2)}
    </span>
  );
}
