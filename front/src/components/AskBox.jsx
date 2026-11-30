import {useState} from 'react';

export default function AskBox({onAsk, loading, isStart = false}) {
  const [question, setQuestion] = useState('');

  function handleSubmit(e) {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || loading) return;
    setQuestion('');
    onAsk(trimmed);
  }

  return (
    <form
      className={isStart ? 'ask-box ask-box--start' : 'ask-box ask-box--chat'}
      onSubmit={handleSubmit}
    >
      <input
        type="text"
        className="ask-input"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="سؤالت را بنویس…"
        aria-label="سؤال دربارهٔ ویکی‌پدیای فارسی"
      />
      <button type="submit" className="ask-submit" disabled={loading}>
        بپرس
      </button>
    </form>
  );
}
