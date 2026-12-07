import { useState } from "react";
import { askQuestion } from "./api.js";
import AskBox from "./components/AskBox.jsx";
import Background from "./components/Background.jsx";
import ChatList from "./components/ChatList.jsx";
import MetricsPanel from "./components/MetricsPanel.jsx";
import Robot from "./components/Robot.jsx";
import { USE_MOCK } from "./config.js";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [metricsOpen, setMetricsOpen] = useState(false);

  const hasStarted = messages.length > 0;

  async function handleAsk(questionText) {
    const userMsg = {
      id: `u-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      role: "user",
      text: questionText,
    };

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const history = [];

      for (let i = 0; i < messages.length - 1; i++) {
        const user = messages[i];
        const assistant = messages[i + 1];

        if (
          user.role === "user" &&
          assistant.role === "assistant" &&
          !assistant.error
        ) {
          history.push(
            { role: "user", content: user.text },
            { role: "assistant", content: assistant.text },
          );
        }
      }
      const data = await askQuestion(questionText, history.slice(-6));
      const assistantMsg = {
        id: `a-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        role: "assistant",
        text: data.answer,
        sources: data.sources,
        steps: data.steps,
        model: data.model,
        prompt_tokens: data.prompt_tokens,
        seconds: data.seconds,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      const errorMsg = {
        id: `e-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        role: "assistant",
        text:
          err instanceof Error && err.message
            ? err.message
            : "خطایی در دریافت پاسخ رخ داد. سرور دانا را بررسی کن و دوباره بپرس.",
        sources: [],
        error: true,
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-root">
      <Background />

      <div className="app-column">
        <header className="top-bar">
          <h1 className="brand-title">دانا</h1>
          <button
            type="button"
            className="metrics-trigger"
            onClick={() => setMetricsOpen(true)}
          >
            دقت و جزئیات
          </button>
        </header>

        {!hasStarted ? (
          <main className="start-stage">
            <Robot compact={false} />
            <p className="start-tagline">
              درباره‌ی ویکی‌پدیای فارسی بپرس؛ جواب را با منبع می‌دهم.
            </p>
            <AskBox isStart={true} loading={loading} onAsk={handleAsk} />
          </main>
        ) : (
          <main className="chat-stage">
            <div className="chat-robot-bar">
              <Robot compact={true} />
            </div>

            <ChatList messages={messages} loading={loading} />

            <div className="chat-footer">
              <AskBox isStart={false} loading={loading} onAsk={handleAsk} />
              {USE_MOCK && (
                <p className="mock-note">
                  حالت آزمایشی (پاسخ‌های نمونه بدون اتصال به سرور)
                </p>
              )}
            </div>
          </main>
        )}
      </div>

      <MetricsPanel open={metricsOpen} onClose={() => setMetricsOpen(false)} />
    </div>
  );
}
