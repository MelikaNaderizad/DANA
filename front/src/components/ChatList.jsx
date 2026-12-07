import { Fragment, useEffect, useRef, useState } from "react";

function renderAnswerWithCitations(text, onCite) {
  const parts = String(text).split(/(\[\d+\])/g);
  return parts.map((part, index) => {
    if (/^\[\d+\]$/.test(part)) {
      const n = Number(part.slice(1, -1));
      return (
        <button
          key={index}
          type="button"
          className="cite-badge"
          onClick={() => onCite(n)}
        >
          {part}
        </button>
      );
    }
    return <Fragment key={index}>{part}</Fragment>;
  });
}

const TOOL_LABELS = {
  search: "جست‌وجو",
  article_get: "مقاله‌ی کامل",
  date_convert: "تبدیل تاریخ",
  years_between: "فاصله‌ی سال",
  calculator: "ماشین‌حساب",
};

function citedTitles(text, sources) {
  const numbers = [...String(text).matchAll(/\[(\d+)\]/g)].map((m) =>
    Number(m[1]),
  );
  const titles = sources
    .filter((s) => numbers.includes(s.n))
    .map((s) => s.title);
  return [...new Set(titles)];
}

function buildMetaLine(msg) {
  const items = [];
  if (msg.model) {
    items.push(`مدل: ${msg.model}`);
  }
  if (msg.prompt_tokens !== undefined && msg.prompt_tokens !== null) {
    items.push(`${msg.prompt_tokens} توکن`);
  }
  if (msg.seconds !== undefined && msg.seconds !== null) {
    items.push(`${msg.seconds} ثانیه`);
  }
  return items.join(" — ");
}

export default function ChatList({ messages, loading }) {
  const endRef = useRef(null);
  const [openSources, setOpenSources] = useState({});

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  function toggleSource(msgId, sourceN) {
    setOpenSources((prev) => ({
      ...prev,
      [msgId]: prev[msgId] === sourceN ? null : sourceN,
    }));
  }

  return (
    <div className="chat-scroll" aria-live="polite">
      <div className="chat-list">
        {messages.map((msg) => {
          if (msg.role === "user") {
            return (
              <div key={msg.id} className="bubble bubble--user">
                {msg.text}
              </div>
            );
          }

          const sources = Array.isArray(msg.sources) ? msg.sources : [];
          const activeSourceN = openSources[msg.id] ?? null;
          const activeSource =
            sources.find((s) => s.n === activeSourceN) || null;
          const metaLine = buildMetaLine(msg);
          const steps = Array.isArray(msg.steps) ? msg.steps : [];
          const cited = citedTitles(msg.text, sources);

          return (
            <div
              key={msg.id}
              className={
                msg.error
                  ? "bubble bubble--assistant bubble--error"
                  : "bubble bubble--assistant"
              }
            >
              <div className="answer-text">
                {renderAnswerWithCitations(msg.text, (n) =>
                  toggleSource(msg.id, n),
                )}
              </div>

              {cited.length > 0 && (
                <div className="cited-from">از مقاله‌ی: {cited.join("، ")}</div>
              )}

              {sources.length > 0 && (
                <div className="sources-wrap">
                  <div className="sources-chips">
                    {sources.map((src) => {
                      const isOpen = activeSourceN === src.n;
                      return (
                        <button
                          key={src.n}
                          type="button"
                          className={
                            isOpen
                              ? "source-chip source-chip--active"
                              : "source-chip"
                          }
                          aria-expanded={isOpen}
                          onClick={() => toggleSource(msg.id, src.n)}
                        >
                          [{src.n}] {src.title}
                        </button>
                      );
                    })}
                  </div>

                  {activeSource && (
                    <div className="source-excerpt">{activeSource.text}</div>
                  )}
                </div>
              )}

              {steps.length > 0 && (
                <details className="steps-wrap">
                  <summary>ابزارهای استفاده‌شده ({steps.length})</summary>
                  <ol className="steps-list">
                    {steps.map((step, i) => (
                      <li key={i}>
                        <strong>{TOOL_LABELS[step.name] || step.name}</strong>
                        <code className="step-args">{step.arguments}</code>
                        <div className="step-result">{step.result}</div>
                      </li>
                    ))}
                  </ol>
                </details>
              )}

              {metaLine && <div className="answer-meta">{metaLine}</div>}
            </div>
          );
        })}

        {loading && (
          <div
            className="bubble bubble--assistant bubble--loading"
            aria-label="در حال جستجو و تولید پاسخ"
          >
            <span className="loading-dots" aria-hidden="true">
              <span className="loading-dot" />
              <span className="loading-dot" />
              <span className="loading-dot" />
            </span>
          </div>
        )}

        <div ref={endRef} />
      </div>
    </div>
  );
}
