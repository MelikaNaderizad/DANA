import {Fragment, useEffect, useRef, useState} from 'react';

function renderAnswerWithCitations(text) {
  const parts = String(text).split(/(\[\d+\])/g);
  return parts.map((part, index) => {
    if (/^\[\d+\]$/.test(part)) {
      return (
        <span key={index} className="cite-badge">
          {part}
        </span>
      );
    }
    return <Fragment key={index}>{part}</Fragment>;
  });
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
  return items.join(' — ');
}

export default function ChatList({messages, loading}) {
  const endRef = useRef(null);
  const [openSources, setOpenSources] = useState({});

  useEffect(() => {
    endRef.current?.scrollIntoView({behavior: 'smooth', block: 'end'});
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
          if (msg.role === 'user') {
            return (
              <div key={msg.id} className="bubble bubble--user">
                {msg.text}
              </div>
            );
          }

          const sources = Array.isArray(msg.sources) ? msg.sources : [];
          const activeSourceN = openSources[msg.id] ?? null;
          const activeSource = sources.find((s) => s.n === activeSourceN) || null;
          const metaLine = buildMetaLine(msg);

          return (
            <div
              key={msg.id}
              className={
                msg.error
                  ? 'bubble bubble--assistant bubble--error'
                  : 'bubble bubble--assistant'
              }
            >
              <div className="answer-text">
                {renderAnswerWithCitations(msg.text)}
              </div>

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
                            isOpen ? 'source-chip source-chip--active' : 'source-chip'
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
                    <div className="source-excerpt">
                      {activeSource.text}
                    </div>
                  )}
                </div>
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
