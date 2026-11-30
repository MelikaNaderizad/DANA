import {useEffect, useRef, useState} from 'react';

export default function Robot({compact = false}) {
  const [waving, setWaving] = useState(false);
  const [showHello, setShowHello] = useState(false);
  const [waveKey, setWaveKey] = useState(0);
  const waveTimerRef = useRef(null);
  const helloTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (waveTimerRef.current) clearTimeout(waveTimerRef.current);
      if (helloTimerRef.current) clearTimeout(helloTimerRef.current);
    };
  }, []);

  function triggerWave() {
    if (waveTimerRef.current) clearTimeout(waveTimerRef.current);
    if (helloTimerRef.current) clearTimeout(helloTimerRef.current);

    setWaving(false);
    setShowHello(false);

    requestAnimationFrame(() => {
      setWaveKey((prev) => prev + 1);
      setWaving(true);
      setShowHello(true);

      waveTimerRef.current = setTimeout(() => {
        setWaving(false);
      }, 1800);

      helloTimerRef.current = setTimeout(() => {
        setShowHello(false);
      }, 2000);
    });
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      triggerWave();
    }
  }

  return (
    <div className={compact ? 'robot-wrap robot-wrap--sm' : 'robot-wrap robot-wrap--lg'}>
      {showHello && (
        <div className="hello-bubble" role="status" aria-live="polite">
          سلام! من دانا هستم.
        </div>
      )}

      <div
        className="robot-float"
        role="button"
        tabIndex={0}
        aria-label="دانا، دستیار هوشمند — برای سلام کلیک کن"
        onClick={triggerWave}
        onKeyDown={handleKeyDown}
      >
        <svg
          className={compact ? 'robot-svg robot-svg--sm' : 'robot-svg robot-svg--lg'}
          viewBox="0 0 120 140"
          width={compact ? 70 : 132}
          height={compact ? 80 : 150}
          overflow="visible"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#c084fc" />
              <stop offset="100%" stopColor="#6d28d9" />
            </linearGradient>
          </defs>

          <line
            x1="60"
            y1="14"
            x2="60"
            y2="30"
            stroke="#c084fc"
            strokeWidth="3"
            strokeLinecap="round"
          />
          <circle
            className="robot-antenna-dot"
            cx="60"
            cy="10"
            r="6"
            fill="#f0abfc"
          />

          <rect x="20" y="30" width="80" height="62" rx="24" fill="url(#g)" />
          <rect x="30" y="42" width="60" height="38" rx="16" fill="#0b0618" />

          <ellipse
            className="robot-eye"
            cx="46"
            cy="61"
            rx="6"
            ry="8"
            fill="#f0abfc"
          />
          <ellipse
            className="robot-eye"
            cx="74"
            cy="61"
            rx="6"
            ry="8"
            fill="#f0abfc"
          />

          <path
            d="M54 72q6 5 12 0"
            fill="none"
            stroke="#c084fc"
            strokeWidth="2.5"
            strokeLinecap="round"
          />

          <rect x="28" y="100" width="14" height="26" rx="7" fill="#9333ea" />
          <circle cx="35" cy="128" r="5.5" fill="#f0abfc" />

          <g key={waveKey} className={waving ? 'arm arm--waving' : 'arm'}>
            <rect x="78" y="100" width="14" height="26" rx="7" fill="#9333ea" />
            <circle cx="85" cy="128" r="5.5" fill="#f0abfc" />
          </g>

          <rect x="38" y="98" width="44" height="30" rx="14" fill="url(#g)" />
          <circle cx="60" cy="113" r="5" fill="#f0abfc" opacity="0.8" />
        </svg>
      </div>
    </div>
  );
}
