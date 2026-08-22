import type { SourceCitation } from "@/types/api";

const CITATION_PATTERN = /\[(\d+(?:\s*,\s*\d+)*)\]/g;

export function AnswerText({
  text,
  sources,
  onCitationClick,
}: {
  text: string;
  sources: SourceCitation[];
  onCitationClick: (index: number) => void;
}) {
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  CITATION_PATTERN.lastIndex = 0;
  while ((match = CITATION_PATTERN.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(<span key={key++}>{text.slice(lastIndex, match.index)}</span>);
    }
    const indices = match[1].split(",").map((s) => parseInt(s.trim(), 10));
    parts.push(
      <span key={key++} className="inline-flex gap-0.5 mx-0.5">
        {indices.map((idx) => {
          const exists = sources.some((s) => s.index === idx);
          return (
            <button
              key={idx}
              disabled={!exists}
              onClick={() => onCitationClick(idx)}
              className="citation-chip disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {idx}
            </button>
          );
        })}
      </span>,
    );
    lastIndex = CITATION_PATTERN.lastIndex;
  }
  if (lastIndex < text.length) {
    parts.push(<span key={key++}>{text.slice(lastIndex)}</span>);
  }

  return <p className="text-[15px] leading-relaxed text-parchment-50 whitespace-pre-wrap">{parts}</p>;
}
