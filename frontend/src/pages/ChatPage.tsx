import { useState, useRef, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { Scale } from "lucide-react";
import { askQuestion } from "@/lib/api";
import { ChatInput } from "@/components/chat/ChatInput";
import { ChatMessageItem } from "@/components/chat/ChatMessageItem";
import type { ChatMessage } from "@/types/api";

const EXAMPLE_QUESTIONS = [
  "What standard applies to qualified immunity claims for police use of force?",
  "How have courts interpreted 'reasonable suspicion' in traffic stops?",
  "What factors determine whether a search warrant is overbroad?",
];

export function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const mutation = useMutation({
    mutationFn: askQuestion,
  });

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = (question: string, courtFilter: string | null) => {
    const userMessage: ChatMessage = { id: crypto.randomUUID(), role: "user", text: question };
    const pendingMessage: ChatMessage = { id: crypto.randomUUID(), role: "assistant", text: "", pending: true };
    setMessages((prev) => [...prev, userMessage, pendingMessage]);

    mutation.mutate(
      { question, session_id: sessionId, court_filter: courtFilter },
      {
        onSuccess: (data) => {
          setSessionId(data.session_id);
          setMessages((prev) =>
            prev.map((m) =>
              m.id === pendingMessage.id
                ? { ...m, pending: false, text: data.answer, response: data }
                : m,
            ),
          );
        },
        onError: () => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === pendingMessage.id
                ? { ...m, pending: false, text: "Something went wrong retrieving an answer. Please try again." }
                : m,
            ),
          );
        },
      },
    );
  };

  return (
    <div className="flex flex-col h-screen">
      <div className="flex-1 overflow-y-auto scrollbar-thin px-6 py-6">
        <div className="max-w-3xl mx-auto space-y-6">
          {messages.length === 0 && (
            <div className="text-center py-16">
              <Scale className="w-10 h-10 text-accent-500 mx-auto mb-4" strokeWidth={1.25} />
              <h1 className="font-serif text-2xl text-parchment-50 mb-2">
                Ask about public federal court records
              </h1>
              <p className="text-sm text-parchment-100/50 max-w-md mx-auto mb-8">
                Every answer is grounded in retrieved case text with inline citations you
                can verify against the original source.
              </p>
              <div className="grid gap-2 max-w-lg mx-auto">
                {EXAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    onClick={() => handleSend(q, null)}
                    className="panel px-4 py-2.5 text-sm text-left text-parchment-100/70 hover:text-parchment-50 hover:border-accent-500/40 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message) => (
            <ChatMessageItem key={message.id} message={message} />
          ))}
          <div ref={bottomRef} />
        </div>
      </div>

      <ChatInput onSend={handleSend} disabled={mutation.isPending} />
    </div>
  );
}
