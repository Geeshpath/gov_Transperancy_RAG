import { useState, KeyboardEvent } from "react";
import { SendHorizontal, Filter } from "lucide-react";

const COURT_OPTIONS = [
  { value: "", label: "All courts" },
  { value: "scotus", label: "Supreme Court" },
  { value: "ca1", label: "1st Circuit" },
  { value: "ca2", label: "2nd Circuit" },
  { value: "ca9", label: "9th Circuit" },
  { value: "ca dc", label: "D.C. Circuit" },
];

export function ChatInput({
  onSend,
  disabled,
}: {
  onSend: (question: string, courtFilter: string | null) => void;
  disabled: boolean;
}) {
  const [value, setValue] = useState("");
  const [court, setCourt] = useState("");

  const submit = () => {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed, court || null);
    setValue("");
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="border-t border-ink-700 bg-ink-950 px-6 py-4">
      <div className="max-w-3xl mx-auto">
        <div className="panel flex items-end gap-2 p-2">
          <textarea
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
            placeholder="Ask about federal court opinions — e.g. 'What standard applies to qualified immunity claims in the 9th Circuit?'"
            className="flex-1 bg-transparent resize-none outline-none text-[15px] text-parchment-50 placeholder:text-parchment-100/30 px-2 py-2 max-h-40"
          />
          <button
            onClick={submit}
            disabled={disabled || !value.trim()}
            className="shrink-0 bg-accent-500 hover:bg-accent-600 disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-md p-2.5 transition-colors"
          >
            <SendHorizontal className="w-4 h-4" />
          </button>
        </div>

        <div className="mt-2 flex items-center gap-2 text-xs text-parchment-100/40">
          <Filter className="w-3 h-3" />
          <select
            value={court}
            onChange={(e) => setCourt(e.target.value)}
            className="bg-transparent border-none outline-none text-parchment-100/60 font-mono"
          >
            {COURT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value} className="bg-ink-900">
                {opt.label}
              </option>
            ))}
          </select>
          <span className="ml-auto">Enter to send · Shift+Enter for new line</span>
        </div>
      </div>
    </div>
  );
}
