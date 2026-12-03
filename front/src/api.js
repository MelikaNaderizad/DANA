import { API_BASE, USE_MOCK } from "./config.js";

const IDK_KEYWORDS = ["دلار", "هوا", "امروز", "فردا", "الان", "دیشب"];

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function askQuestion(question, history = []) {
  const trimmed = question.trim();

  if (USE_MOCK) {
    await delay(1200);

    const isTimeOrPersonal = IDK_KEYWORDS.some((kw) => trimmed.includes(kw));
    if (isTimeOrPersonal) {
      return {
        answer: "نمی‌دانم.",
        sources: [],
      };
    }

    return {
      answer:
        "این پاسخ نمونه است. وقتی سرور دانا وصل شود، جواب واقعی با شماره‌ی منبع اینجا می‌آید. [1] [2]",
      sources: [
        {
          n: 1,
          title: "ویکی‌پدیای فارسی",
          text: "ویکی‌پدیای فارسی نسخهٔ فارسی دانشنامهٔ آزاد ویکی‌پدیا است که در دی ۱۳۸۲ بنیان‌گذاری شد و مقاله‌های گوناگونی در حوزه‌های علمی، تاریخی، جغرافیایی و فرهنگی دارد.",
        },
        {
          n: 2,
          title: "پرسش و پاسخ مبتنی بر بازیابی",
          text: "در این سامانه ابتدا قطعه‌های متنی مرتبط از میان مقاله‌های نمایه‌شده بازیابی می‌شوند و سپس مدل زبانی پاسخ را همراه با شماره‌ی منبع تولید می‌کند.",
        },
      ],
      model: "gpt-4o-mini",
      prompt_tokens: 812,
      seconds: 1.2,
    };
  }

  let response;
  try {
    response = await fetch(`${API_BASE}/api/agent`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        question: trimmed,
        k: 3,
        history: history,
      }),
    });
  } catch {
    throw new Error(
      "ارتباط با سرور دانا برقرار نشد. سرور دانا را بررسی کن و دوباره بپرس.",
    );
  }

  if (!response.ok) {
    throw new Error(
      `سرور دانا پاسخ ناموفق داد (کد ${response.status}). سرور دانا را بررسی کن و دوباره بپرس.`,
    );
  }

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(
      "پاسخ دریافتی از سرور دانا قابل خواندن نبود. سرور دانا را بررسی کن و دوباره بپرس.",
    );
  }

  if (!data || typeof data.answer !== "string") {
    throw new Error(
      "ساختار پاسخ سرور دانا معتبر نبود. سرور دانا را بررسی کن و دوباره بپرس.",
    );
  }

  return {
    answer: data.answer,
    sources: Array.isArray(data.sources) ? data.sources : [],
    steps: Array.isArray(data.steps) ? data.steps : [],
    model: data.model,
    prompt_tokens: data.prompt_tokens,
    seconds: data.seconds,
  };
}
