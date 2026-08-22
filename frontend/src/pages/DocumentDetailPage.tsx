import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { getDocument } from "@/lib/api";

export function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading, isError } = useQuery({
    queryKey: ["document", id],
    queryFn: () => getDocument(id!),
    enabled: !!id,
  });

  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin px-8 py-8">
      <div className="max-w-3xl mx-auto">
        <Link
          to="/documents"
          className="inline-flex items-center gap-1 text-xs text-parchment-100/50 hover:text-parchment-50 mb-6"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to document search
        </Link>

        {isLoading && <p className="text-sm text-parchment-100/40">Loading document…</p>}
        {isError && <p className="text-sm text-signal-red">Failed to load this document.</p>}

        {data && (
          <>
            <h1 className="font-serif text-2xl text-parchment-50 mb-2">{data.case_name ?? "Untitled document"}</h1>
            <div className="flex flex-wrap items-center gap-3 text-xs text-parchment-100/50 font-mono mb-6">
              {data.court && <span>{data.court}</span>}
              {data.docket_number && <span>Docket {data.docket_number}</span>}
              {data.citation && <span>{data.citation}</span>}
              {data.filed_date && <span>{new Date(data.filed_date).toLocaleDateString()}</span>}
              <a
                href={data.source_url}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1 text-accent-500 hover:text-accent-600"
              >
                <ExternalLink className="w-3 h-3" /> Original source
              </a>
            </div>

            <div className="panel p-6">
              <p className="text-sm leading-relaxed text-parchment-100/80 whitespace-pre-wrap font-serif">
                {data.cleaned_text ?? "No extracted text available for this document."}
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
