import {
  ArrowRight,
  BookOpen,
  Clock3,
  Search,
  ShieldCheck,
  Sparkles,
  Star,
} from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { findQuizByCode } from "../../api/publicQuizApi";

function HomePage() {
  const navigate = useNavigate();

  const [quizCode, setQuizCode] = useState("");
  const [errorMessage, setErrorMessage] =
    useState("");
  const [isLoading, setIsLoading] =
    useState(false);

  function handleCodeChange(event) {
    const value = event.target.value
      .toUpperCase()
      .replace(/\s/g, "");

    setQuizCode(value);
    setErrorMessage("");
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const normalizedCode = quizCode
      .trim()
      .toUpperCase();

    if (!normalizedCode) {
      setErrorMessage(
        "Masukkan kode kuis terlebih dahulu.",
      );
      return;
    }

    setIsLoading(true);
    setErrorMessage("");

    try {
      const quiz = await findQuizByCode(
        normalizedCode,
      );

      sessionStorage.setItem(
        "selectedQuiz",
        JSON.stringify(quiz),
      );

      navigate(`/quiz/${quiz.id}/join`, {
        state: {
          quiz,
        },
      });
    } catch (error) {
      if (error.status === 404) {
        setErrorMessage(
          "Kode kuis tidak ditemukan atau kuis sudah ditutup.",
        );
      } else {
        setErrorMessage(
          "Server belum dapat dihubungi. Coba lagi sebentar.",
        );
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <section className="mx-auto grid min-h-[calc(100vh-160px)] max-w-6xl items-center gap-12 px-5 py-10 sm:px-8 lg:grid-cols-[1.05fr_0.95fr] lg:py-16">
      <div className="text-center lg:text-left">
        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-violet-200 bg-white/80 px-4 py-2 text-sm font-extrabold text-violet-700 shadow-sm backdrop-blur-md">
          <Sparkles size={17} />
          Kuis seru untuk siswa
        </div>

        <h1 className="mx-auto max-w-3xl text-4xl leading-[1.1] font-black tracking-tight text-slate-900 sm:text-5xl lg:mx-0 lg:text-6xl">
          Matematika jadi lebih{" "}
          <span className="bg-gradient-to-r from-violet-600 via-blue-600 to-cyan-500 bg-clip-text text-transparent">
            mudah dan menyenangkan!
          </span>
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 font-medium text-slate-600 lg:mx-0">
          Masukkan kode dari guru, jawab soal sesuai
          waktunya, dan lihat hasil belajarmu.
        </p>

        <div className="mt-8 flex flex-wrap justify-center gap-3 lg:justify-start">
          <FeatureBadge
            icon={BookOpen}
            text="Kelas 1–6"
            color="blue"
          />

          <FeatureBadge
            icon={Clock3}
            text="Kuis bertimer"
            color="violet"
          />

          <FeatureBadge
            icon={ShieldCheck}
            text="Aman untuk siswa"
            color="cyan"
          />
        </div>
      </div>

      <div className="relative mx-auto w-full max-w-lg">
        <div className="absolute -top-5 -right-4 z-20 flex h-16 w-16 rotate-12 items-center justify-center rounded-2xl bg-yellow-300 shadow-lg shadow-yellow-100">
          <Star
            className="fill-yellow-600 text-yellow-700"
            size={32}
          />
        </div>

        <div className="relative rounded-[2rem] border border-white/90 bg-white/90 p-6 shadow-2xl shadow-blue-200/60 backdrop-blur-xl sm:p-9">
          <div className="mb-7 text-center">
            <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-500 to-violet-600 text-white shadow-lg shadow-blue-200">
              <Search size={30} strokeWidth={2.5} />
            </div>

            <h2 className="text-2xl font-black text-slate-900">
              Ikuti Kuis
            </h2>

            <p className="mt-2 font-medium text-slate-500">
              Masukkan kode kuis yang diberikan guru.
            </p>
          </div>

          <form onSubmit={handleSubmit}>
            <label
              htmlFor="quiz-code"
              className="mb-2 block text-sm font-extrabold text-slate-700"
            >
              Kode Kuis
            </label>

            <input
              id="quiz-code"
              type="text"
              value={quizCode}
              onChange={handleCodeChange}
              placeholder="Contoh: MATH2-UFLV"
              autoComplete="off"
              maxLength={20}
              className={[
                "h-16 w-full rounded-2xl",
                "border-2 bg-slate-50 px-5",
                "text-center text-xl font-black",
                "tracking-[0.12em] text-slate-900",
                "outline-none transition",
                "placeholder:text-base",
                "placeholder:font-semibold",
                "placeholder:tracking-normal",
                errorMessage
                  ? "border-red-300 focus:border-red-500 focus:ring-4 focus:ring-red-100"
                  : "border-slate-200 focus:border-violet-500 focus:ring-4 focus:ring-violet-100",
              ].join(" ")}
            />

            {errorMessage && (
              <div
                role="alert"
                className="mt-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-center text-sm font-bold text-red-700"
              >
                {errorMessage}
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className={[
                "mt-5 flex h-16 w-full",
                "items-center justify-center gap-3",
                "rounded-2xl",
                "bg-gradient-to-r",
                "from-violet-600 to-blue-600",
                "text-lg font-black text-white",
                "shadow-lg shadow-violet-200",
                "transition",
                "hover:-translate-y-0.5",
                "hover:shadow-xl",
                "focus:ring-4",
                "focus:ring-violet-200",
                "focus:outline-none",
                "disabled:translate-y-0",
                "disabled:opacity-60",
              ].join(" ")}
            >
              {isLoading
                ? "Mencari kuis..."
                : "Temukan Kuis"}

              {!isLoading && (
                <ArrowRight
                  size={22}
                  strokeWidth={2.8}
                />
              )}
            </button>
          </form>

          <p className="mt-5 text-center text-xs leading-5 font-semibold text-slate-400">
            Pastikan kode sudah sesuai dengan yang
            diberikan oleh guru.
          </p>
        </div>
      </div>
    </section>
  );
}

function FeatureBadge({
  icon: Icon,
  text,
  color,
}) {
  const colorClasses = {
    blue: "border-blue-200 bg-blue-50 text-blue-700",
    violet:
      "border-violet-200 bg-violet-50 text-violet-700",
    cyan: "border-cyan-200 bg-cyan-50 text-cyan-700",
  };

  return (
    <div
      className={[
        "inline-flex items-center gap-2",
        "rounded-full border px-4 py-2",
        "text-sm font-extrabold",
        colorClasses[color],
      ].join(" ")}
    >
      <Icon size={17} />
      {text}
    </div>
  );
}

export default HomePage;