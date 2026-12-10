import { useEffect } from "react";
import {
  FAITHFULNESS_METRICS,
  GENERATION_METRICS,
  IDK_METRICS,
  LIMITATIONS_INFO,
  RETRIEVAL_METRICS,
  SYSTEM_INFO,
} from "../metrics.js";

function MetricGroup({ group }) {
  return (
    <section className="metrics-section">
      <h3 className="metrics-section-title">{group.title}</h3>
      <div className="metrics-grid">
        {group.cards.map((card) => (
          <div key={card.label} className="metric-card">
            <div className="metric-value">{card.value}</div>
            <div className="metric-label">{card.label}</div>
          </div>
        ))}
      </div>
      <details className="formula-details">
        <summary className="formula-summary">فرمول و محاسبه</summary>
        <pre className="formula-box" dir="ltr">
          {group.formula}
        </pre>
      </details>
    </section>
  );
}

export default function MetricsPanel({ open, onClose }) {
  useEffect(() => {
    if (!open) return;

    function handleKeyDown(e) {
      if (e.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="metrics-overlay" onClick={onClose}>
      <aside
        className="metrics-panel"
        role="dialog"
        aria-modal="true"
        aria-label="دقت و جزئیات"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="metrics-header">
          <h2 className="metrics-title">دقت و جزئیات</h2>
          <button type="button" className="metrics-close" onClick={onClose}>
            بستن
          </button>
        </div>

        <div className="metrics-body">
          <MetricGroup group={RETRIEVAL_METRICS} />
          <MetricGroup group={GENERATION_METRICS} />
          <MetricGroup group={FAITHFULNESS_METRICS} />
          <MetricGroup group={IDK_METRICS} />

          <section className="metrics-section">
            <h3 className="metrics-section-title">{SYSTEM_INFO.title}</h3>
            <ul className="metrics-list">
              {SYSTEM_INFO.items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>

          <section className="metrics-section">
            <h3 className="metrics-section-title">{LIMITATIONS_INFO.title}</h3>
            <ul className="metrics-list">
              {LIMITATIONS_INFO.items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>
        </div>
      </aside>
    </div>
  );
}
