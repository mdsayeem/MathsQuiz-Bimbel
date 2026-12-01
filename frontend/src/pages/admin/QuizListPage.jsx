import {
  BarChart3,
  Clock3,
  Edit3,
  Eye,
  Plus,
  Trash2,
} from "lucide-react";
import {
  useEffect,
  useState,
} from "react";
import { Link } from "react-router-dom";

import { admin } from "../../api";
import {
  Alert,
  Button,
  Card,
  Spinner,
} from "../../components/UI";


function QuizListPage() {
  const [quizData, setQuizData] =
    useState(null);

  const [errorMessage, setErrorMessage] =
    useState("");

  const [
    deletingQuizId,
    setDeletingQuizId,
  ] = useState(null);

  async function loadQuizzes() {
    setErrorMessage("");

    try {
      const response =
        await admin.quizzes({
          page: 1,
          page_size: 100,
        });

      setQuizData(response);
    } catch (error) {
      setErrorMessage(
        getErrorMessage(
          error,
          "Daftar kuis tidak dapat dimuat.",
        ),
      );
    }
  }

  useEffect(() => {
    loadQuizzes();
  }, []);

  async function handleDeleteQuiz(
    quiz,
  ) {
    const confirmationMessage = [
      `Hapus kuis "${quiz.title}"?`,
      "",
      `Status kuis: ${getStatusLabel(
        quiz.status,
      )}`,
      "",
      "PERINGATAN:",
      "Semua pertanyaan, percobaan siswa, jawaban, dan hasil kuis akan dihapus permanen.",
      "",
      "Tindakan ini tidak dapat dibatalkan.",
    ].join("\n");

    const confirmed =
      window.confirm(
        confirmationMessage,
      );

    if (!confirmed) {
      return;
    }

    setDeletingQuizId(quiz.id);
    setErrorMessage("");

    try {
      await admin.deleteQuiz(
        quiz.id,
      );

      setQuizData(
        (currentData) => ({
          ...currentData,

          total: Math.max(
            0,
            currentData.total - 1,
          ),

          items:
            currentData.items.filter(
              (item) =>
                item.id !== quiz.id,
            ),
        }),
      );
    } catch (error) {
      setErrorMessage(
        getErrorMessage(
          error,
          "Kuis tidak dapat dihapus.",
        ),
      );
    } finally {
      setDeletingQuizId(null);
    }
  }

  if (
    !quizData &&
    !errorMessage
  ) {
    return <Spinner />;
  }

  return (
    <>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-black text-slate-900">
            Semua Kuis
          </h1>

          <p className="mt-1 font-medium text-slate-500">
            Buat dan kelola kuis
            matematika untuk siswa.
          </p>
        </div>

        <Link
          to="/admin/quizzes/new"
          className="w-full sm:w-auto"
        >
          <Button className="w-full">
            <Plus size={19} />

            Buat Kuis
          </Button>
        </Link>
      </div>

      {errorMessage && (
        <div className="mt-5">
          <Alert>
            {errorMessage}
          </Alert>
        </div>
      )}

      {quizData?.items.length ===
      0 ? (
        <EmptyQuizList />
      ) : (
        <div className="mt-7 space-y-4">
          {quizData?.items.map(
            (quiz) => (
              <QuizCard
                key={quiz.id}
                quiz={quiz}
                deleting={
                  deletingQuizId ===
                  quiz.id
                }
                onDelete={() =>
                  handleDeleteQuiz(
                    quiz,
                  )
                }
              />
            ),
          )}
        </div>
      )}
    </>
  );
}


function QuizCard({
  quiz,
  deleting,
  onDelete,
}) {
  const isDraft =
    quiz.status === "DRAFT";

  return (
    <Card>
      <div className="flex flex-col gap-5 lg:flex-row lg:items-center">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap gap-2">
            <span className="rounded-full bg-violet-100 px-3 py-1 text-xs font-black text-violet-700">
              Kelas {quiz.grade}
            </span>

            <StatusBadge
              status={quiz.status}
            />
          </div>

          <h2 className="mt-3 break-words text-xl font-black text-slate-900">
            {quiz.title}
          </h2>

          {quiz.description && (
            <p className="mt-2 line-clamp-2 text-sm leading-6 font-medium text-slate-500">
              {quiz.description}
            </p>
          )}

          <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm font-bold text-slate-500">
            <span className="flex items-center gap-2">
              <Clock3 size={17} />

              {quiz.duration_minutes}
              {" "}menit
            </span>

            <span>
              Nilai lulus:{" "}
              {
                quiz.passing_percentage
              }
              %
            </span>

            {quiz.quiz_code && (
              <span className="font-black tracking-wider text-violet-700">
                {quiz.quiz_code}
              </span>
            )}
          </div>
        </div>

        <div className="grid gap-2 sm:grid-cols-2 lg:flex lg:flex-wrap lg:justify-end">
          <Link
            to={`/admin/quizzes/${quiz.id}`}
            className="w-full lg:w-auto"
          >
            <Button
              variant="secondary"
              className="w-full"
            >
              <Eye size={18} />
              Kelola
            </Button>
          </Link>

          <Link
            to={`/admin/quizzes/${quiz.id}/results`}
            className="w-full lg:w-auto"
          >
            <Button
              variant="secondary"
              className="w-full"
            >
              <BarChart3 size={18} />
              Hasil
            </Button>
          </Link>

          {isDraft && (
            <Link
              to={`/admin/quizzes/${quiz.id}/edit`}
              className="w-full lg:w-auto"
            >
              <Button
                variant="secondary"
                className="w-full"
              >
                <Edit3 size={18} />
                Edit
              </Button>
            </Link>
          )}

          {/* Delete is available for every status */}
          <Button
            type="button"
            variant="danger"
            loading={deleting}
            onClick={onDelete}
            className="w-full lg:w-auto"
          >
            <Trash2 size={18} />

            Hapus
          </Button>
        </div>
      </div>

      {quiz.status !== "DRAFT" && (
        <p className="mt-5 border-t border-red-100 pt-4 text-xs font-semibold text-red-500">
          Menghapus kuis ini juga akan
          menghapus semua jawaban dan
          hasil siswa secara permanen.
        </p>
      )}
    </Card>
  );
}


function EmptyQuizList() {
  return (
    <Card className="mt-7 text-center">
      <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-violet-100 text-violet-700">
        <Plus size={30} />
      </div>

      <h2 className="mt-5 text-xl font-black text-slate-900">
        Belum ada kuis
      </h2>

      <p className="mt-2 text-slate-500">
        Buat kuis pertama untuk mulai
        menerima jawaban siswa.
      </p>

      <Link
        to="/admin/quizzes/new"
        className="mt-6 inline-flex"
      >
        <Button>
          Buat Kuis Pertama
        </Button>
      </Link>
    </Card>
  );
}


function StatusBadge({
  status,
}) {
  const classes = {
    DRAFT:
      "bg-slate-100 text-slate-700",

    PUBLISHED:
      "bg-emerald-100 text-emerald-700",

    CLOSED:
      "bg-red-100 text-red-700",
  };

  return (
    <span
      className={[
        "rounded-full px-3 py-1",
        "text-xs font-black",
        classes[status] ||
          classes.DRAFT,
      ].join(" ")}
    >
      {getStatusLabel(status)}
    </span>
  );
}


function getStatusLabel(status) {
  const labels = {
    DRAFT: "Draft",
    PUBLISHED: "Dipublikasikan",
    CLOSED: "Ditutup",
  };

  return labels[status] || status;
}


function getErrorMessage(
  error,
  fallbackMessage,
) {
  if (
    typeof error?.message ===
    "string"
  ) {
    return error.message;
  }

  if (
    typeof error?.message
      ?.message === "string"
  ) {
    return error.message.message;
  }

  return fallbackMessage;
}


export default QuizListPage;