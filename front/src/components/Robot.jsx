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
          viewBox="0 0 200 220"
          width={compact ? 70 : 132}
          height={compact ? 80 : 150}
          overflow="visible"
          aria-hidden="true"
        >
          <rect className="robot-antenna" x="88" y="4" width="24" height="30" rx="3" fill="#000" />
          <rect x="26" y="30" width="148" height="106" rx="24" fill="#000" />
          <rect x="42" y="45" width="116" height="76" rx="12" fill="#fde7f4" />
          <rect x="55" y="45" width="103" height="64" rx="10" fill="#ffffff" />
          <rect className="robot-eye" x="80" y="62" width="14" height="32" rx="7" fill="#000" />
          <rect className="robot-eye" x="116" y="62" width="14" height="32" rx="7" fill="#000" />
          <rect x="76" y="142" width="64" height="34" rx="4" fill="#000" />
          <rect x="76" y="176" width="22" height="38" rx="3" fill="#000" />
          <rect x="112" y="176" width="28" height="22" rx="3" fill="#000" />
          <rect x="18" y="152" width="30" height="46" rx="4" fill="#000" />
          <rect key={waveKey} className={waving ? 'arm arm--waving' : 'arm'} x="146" y="158" width="38" height="26" rx="4" fill="#000" />
        </svg>
      </div>
    </div>
  );
}
