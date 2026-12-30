"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUp, Bot, Loader2, RotateCcw, User } from "lucide-react";

import { Markdown } from "@/components/markdown";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { sendMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

type Message = {
  role: "user" | "assistant";
  content: string;
  error?: boolean;
};

const SUGGESTIONS = [
  "How do I get started?",
  "How do I reset my password?",
  "I want to talk to a human.",
];

export function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function ask(question: string) {
    const text = question.trim();
    if (!text || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");
    setLoading(true);
    try {
      const res = await sendMessage({ question: text, thread_id: threadId });
      setThreadId(res.thread_id);
      setMessages((prev) => [...prev, { role: "assistant", content: res.answer }]);
    } catch (err) {
      const detail = err instanceof Error ? err.message : "Unknown error";
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Could not reach the agent (${detail}). Is the API running on port 8000?`,
          error: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function reset() {
    setMessages([]);
    setThreadId(null);
    setInput("");
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col rounded-lg border">
      <div className="flex items-center justify-between border-b px-4 py-2">
        <span className="text-muted-foreground font-mono text-xs">
          {threadId ? `thread ${threadId.slice(0, 8)}` : "new conversation"}
        </span>
        <Button
          variant="ghost"
          size="sm"
          onClick={reset}
          disabled={loading || messages.length === 0}
        >
          <RotateCcw />
          New chat
        </Button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
            <Bot className="text-muted-foreground size-8" />
            <p className="text-muted-foreground text-sm">
              Ask a question about the documentation.
            </p>
            <div className="flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((s) => (
                <Button key={s} variant="outline" size="sm" onClick={() => ask(s)}>
                  {s}
                </Button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto flex max-w-3xl flex-col gap-6">
            {messages.map((m, i) => (
              <MessageRow key={i} message={m} />
            ))}
            {loading && (
              <div className="text-muted-foreground flex items-center gap-3 text-sm">
                <Avatar role="assistant" />
                <Loader2 className="size-4 animate-spin" />
                Searching the docs...
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <form
        className="border-t p-3"
        onSubmit={(e) => {
          e.preventDefault();
          ask(input);
        }}
      >
        <div className="mx-auto flex max-w-3xl items-end gap-2">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                ask(input);
              }
            }}
            placeholder="Ask a question about the docs... (Shift+Enter for a new line)"
            rows={1}
            className="max-h-40 min-h-10 resize-none"
            disabled={loading}
          />
          <Button
            type="submit"
            size="icon"
            disabled={loading || !input.trim()}
            aria-label="Send"
          >
            <ArrowUp />
          </Button>
        </div>
      </form>
    </div>
  );
}

function Avatar({ role }: { role: Message["role"] }) {
  const Icon = role === "user" ? User : Bot;
  return (
    <div
      className={cn(
        "flex size-7 shrink-0 items-center justify-center rounded-full",
        role === "user" ? "bg-muted" : "bg-primary text-primary-foreground",
      )}
    >
      <Icon className="size-4" />
    </div>
  );
}

function MessageRow({ message }: { message: Message }) {
  const isUser = message.role === "user";
  return (
    <div className={cn("flex gap-3", isUser && "flex-row-reverse")}>
      <Avatar role={message.role} />
      <div
        className={cn(
          "max-w-[85%] rounded-lg px-3 py-2 text-sm",
          isUser && "bg-muted whitespace-pre-wrap",
          message.error && "border-destructive/50 text-destructive border",
        )}
      >
        {isUser ? message.content : <Markdown>{message.content}</Markdown>}
      </div>
    </div>
  );
}
