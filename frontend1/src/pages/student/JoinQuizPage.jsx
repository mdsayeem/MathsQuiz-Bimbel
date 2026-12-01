import {
  ArrowLeft,
  Clock3,
  GraduationCap,
  ListChecks,
} from "lucide-react";
import {
  Link,
  useLocation,
  useParams,
} from "react-router-dom";

function JoinQuizPage() {
  const { quizId } = useParams();
  const location = useLocation();

  const storedQuiz = sessionStorage.getItem(
    "selectedQuiz",
  );

  const quiz =
    location.state?.quiz ||
    (storedQuiz ? JSON.parse(storedQuiz) : null);

  if (!quiz || quiz.id !== quizId) {
    return (
      <section className="mx-auto flex min-h-[70vh] max-w-lg items-center px-5 py-12">
        <div className="w-full rounded-[2rem] border border-white bg-white/90 p-8 text-center shadow-xl">
          <h1 className="text-2xl font-black text-slate-900">
            Data kuis tidak ditemukan
          </h1>

          <p className="mt-3 font-medium text-slate-500">
            Silakan masukkan kembali kode kuis.
          </p>

          <Link
            to="/"
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-violet-600 px-5 py-3 font-bold text-white"
          >
            <ArrowLeft size={18} />
            Kembali
          </Link>
        </div>
      </section>
    );
  }

  return (
    <section className="mx-auto flex min-h-[70vh] max-w-xl items-center px-5 py-12">
      <div className="w-full rounded-[2rem] border border-white/90 bg-white/90 p-7 shadow-2xl shadow-blue-200/50 backdrop-blur-xl sm:p-10">
        <div className="mb-6 inline-flex rounded-full bg-violet-100 px-4 py-2 text-sm font-black text-violet-700">
          Kelas {quiz.grade}
        </div>

        <h1 className="text-3xl font-black text-slate-900">
          {quiz.title}
        </h1>

        {quiz.description && (
          <p className="mt-3 leading-7 font-medium text-slate-500">
            {quiz.description}
          </p>
        )}

        <div className="mt-7 grid gap-3 sm:grid-cols-3">
          <InfoCard
            icon={GraduationCap}
            label="Kelas"
            value={quiz.grade}
          />

          <InfoCard
            icon={Clock3}
            label="Waktu"
            value={`${quiz.duration_minutes} menit`}
          />

          <InfoCard
            icon={ListChecks}
            label="Soal"
            value={quiz.question_count}
          />
        </div>

        <div className="mt-8 rounded-2xl border border-blue-100 bg-blue-50 p-5 text-sm leading-6 font-semibold text-blue-800">
          Langkah berikutnya adalah memasukkan nama
          siswa, membaca petunjuk, lalu memulai kuis.
        </div>

        <div className="mt-7 flex flex-col gap-3 sm:flex-row">
          <Link
            to="/"
            className="flex h-14 flex-1 items-center justify-center gap-2 rounded-2xl border-2 border-slate-200 font-extrabold text-slate-600 transition hover:border-slate-300 hover:bg-slate-50"
          >
            <ArrowLeft size={19} />
            Kembali
          </Link>

          <button
            type="button"
            disabled
            className="h-14 flex-[1.4] rounded-2xl bg-gradient-to-r from-violet-600 to-blue-600 font-black text-white opacity-60"
          >
            Masukkan Nama
          </button>
        </div>
      </div>
    </section>
  );
}

function InfoCard({
  icon: Icon,
  label,
  value,
}) {
  return (
    <div className="rounded-2xl bg-slate-50 p-4 text-center">
      <Icon
        className="mx-auto text-violet-600"
        size={23}
      />

      <p className="mt-2 text-xs font-bold tracking-wider text-slate-400 uppercase">
        {label}
      </p>

      <p className="mt-1 font-black text-slate-800">
        {value}
      </p>
    </div>
  );
}

export default JoinQuizPage;