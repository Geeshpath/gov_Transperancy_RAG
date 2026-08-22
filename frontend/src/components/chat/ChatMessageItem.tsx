import { useState, useRef } from "react";
import { AlertTriangle, Zap, Clock } from "lucide-react";
import { AnswerText } from "./AnswerText";
import { SourceCard } from "./SourceCard";
import type { ChatMessage } from "@/types/api";

export function ChatMessageItem({ message }: { message: ChatMessage }) {
  const [showEvidence, setShowEvidence] = useState(false);
  const sourceRefs = useRef<Record<number, HTMLDivElement | null>>({});

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-2xl bg-accent-500 text-white rounded-lg rounded-tr-sm px-4 py-2.5 text-[15px]">
          {message.text}
        </div>
      </div>
    );
  }

  if (message.pending) {
    return (
      <div className="flex items-center gap-2 text-parchment-100/50 text-sm">
        <span className="w-1.5 h-1.5 rounded-full bg-accent-500 animate-pulse" />
        Retrieving evidence and generating a grounded answer…
      </div>
    );
  }

  const response = message.response;
  if (!response) return null;

  const scrollToSource = (index: number) => {
    setShowEvidence(true);
    requestAnimationFrame(() => {
      sourceRefs.current[index]?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  };

  return (
    <div className="space-y-3">
      {response.is_low_confidence && (
        <div className="flex items-center gap-2 text-signal-amber text-xs bg-signal-amber/10 border border-signal-amber/30 rounded-md px-3 py-2">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          Low confidence: the model did not cite any specific source for this answer.
        </div>
      )}

      <div className="panel p-4">
        <AnswerText text={response.answer} sources={response.sources} onCitationClick={scrollToSource} />

        <div className="mt-3 pt-3 border-t border-ink-700 flex items-center justify-between text-xs text-parchment-100/40">
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {Math.round(response.timings_ms.total_ms ?? 0)}ms
            </span>
            {response.was_cache_hit && (
              <span className="flex items-center gap-1 text-signal-green">
                <Zap className="w-3 h-3" />
                cached
              </span>
            )}
            <span className="font-mono">{response.model}</span>
          </div>
          <button
            onClick={() => setShowEvidence((s) => !s)}
            className="text-accent-500 hover:text-accent-600 font-medium"
          >
            {showEvidence ? "Hide evidence" : `Inspect evidence (${response.sources.length})`}
          </button>
        </div>
      </div>

      {showEvidence && (
        <div className="grid gap-2 pl-2 border-l-2 border-ink-700">
          {response.sources.map((source) => (
            <div key={source.chunk_id} ref={(el) => (sourceRefs.current[source.index] = el)}>
              <SourceCard source={source} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
