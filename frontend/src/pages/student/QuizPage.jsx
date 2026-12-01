import {
  Check,
  ChevronLeft,
  ChevronRight,
  Clock3,
  LoaderCircle,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import {
  useNavigate,
  useParams,
} from "react-router-dom";

import { student } from "../../api";
import {
  Alert,
  Button,
  Card,
  Spinner,
} from "../../components/UI";
import { read } from "../../utils/storage";


function QuizPage() {
  const { attemptId } = useParams();
  const navigate = useNavigate();

  const activeAttempt = read("activeAttempt");

  const [attemptData, setAttemptData] =
    useState(null);

  const [
    currentQuestionIndex,
    setCurrentQuestionIndex,
  ] = useState(0);

  const [
    secondsRemaining,
    setSecondsRemaining,
  ] = useState(0);

  const [saveStatus, setSaveStatus] =
    useState("idle");

  const [errorMessage, setErrorMessage] =
    useState("");

  const autoSubmitStarted = useRef(false);
  const saveStatusTimer = useRef(null);

  const currentQuestion =
    attemptData?.questions?.[
      currentQuestionIndex
    ];

  useEffect(() => {
    if (
      !activeAttempt ||
      activeAttempt.attemptId !== attemptId
    ) {
      navigate("/", {
        replace: true,
      });

      return;
    }

    async function fetchAttempt() {
      try {
        const response = await student.load(
          attemptId,
          activeAttempt.attemptToken,
        );

        setAttemptData(response);
      } catch (error) {
        setErrorMessage(
          getErrorMessage(
            error,
            "Kuis tidak dapat dimuat.",
          ),
        );
      }
    }

    fetchAttempt();
  }, [attemptId, navigate]);

  useEffect(() => {
    if (!attemptData || !activeAttempt) {
      return undefined;
    }

    async function updateTimer() {
      const expirationTime = new Date(
        attemptData.expires_at,
      ).getTime();

      const remainingSeconds = Math.max(
        0,
        Math.floor(
          (expirationTime - Date.now()) /
            1000,
        ),
      );

      setSecondsRemaining(
        remainingSeconds,
      );

      if (
        remainingSeconds === 0 &&
        !autoSubmitStarted.current
      ) {
        autoSubmitStarted.current = true;

        try {
          await student.submit(
            attemptId,
            activeAttempt.attemptToken,
          );

          navigate(
            `/attempt/${attemptId}/result`,
            {
              replace: true,
            },
          );
        } catch (error) {
          autoSubmitStarted.current = false;

          setErrorMessage(
            getErrorMessage(
              error,
              "Kuis tidak dapat dikumpulkan.",
            ),
          );
        }
      }
    }

    updateTimer();

    const timerId = window.setInterval(
      updateTimer,
      1000,
    );

    return () => {
      window.clearInterval(timerId);
    };
  }, [
    activeAttempt,
    attemptData,
    attemptId,
    navigate,
  ]);

  useEffect(() => {
    return () => {
      if (saveStatusTimer.current) {
        window.clearTimeout(
          saveStatusTimer.current,
        );
      }
    };
  }, []);

  function updateQuestionLocally(
    questionId,
    answerBody,
  ) {
    setAttemptData((currentData) => ({
      ...currentData,
      questions:
        currentData.questions.map(
          (question) =>
            question.id === questionId
              ? {
                  ...question,
                  ...answerBody,
                }
              : question,
        ),
    }));
  }

  function restoreQuestion(
    previousQuestion,
  ) {
    setAttemptData((currentData) => ({
      ...currentData,
      questions:
        currentData.questions.map(
          (question) =>
            question.id ===
            previousQuestion.id
              ? previousQuestion
              : question,
        ),
    }));
  }

  async function saveQuestionAnswer(
    question,
    answerBody,
  ) {
    const previousQuestion = {
      ...question,
      selected_option_ids: [
        ...(question.selected_option_ids ||
          []),
      ],
    };

    /*
     * Optimistic UI:
     * show the selection immediately instead
     * of waiting for FastAPI and Neon.
     */
    updateQuestionLocally(
      question.id,
      answerBody,
    );

    setSaveStatus("saving");
    setErrorMessage("");

    if (saveStatusTimer.current) {
      window.clearTimeout(
        saveStatusTimer.current,
      );
    }

    try {
      await student.save(
        attemptId,
        question.id,
        activeAttempt.attemptToken,
        answerBody,
      );

      setSaveStatus("saved");

      saveStatusTimer.current =
        window.setTimeout(() => {
          setSaveStatus("idle");
        }, 1200);
    } catch (error) {
      /*
       * Return to the previous answer if
       * saving fails.
       */
      restoreQuestion(
        previousQuestion,
      );

      setSaveStatus("error");

      setErrorMessage(
        getErrorMessage(
          error,
          "Jawaban tidak dapat disimpan.",
        ),
      );
    }
  }

  async function handleSubmitQuiz() {
    const confirmed =
      window.confirm(
        "Apakah kamu yakin ingin mengumpulkan jawaban?",
      );

    if (!confirmed) {
      return;
    }

    setSaveStatus("submitting");
    setErrorMessage("");

    try {
      await student.submit(
        attemptId,
        activeAttempt.attemptToken,
      );

      navigate(
        `/attempt/${attemptId}/result`,
        {
          replace: true,
        },
      );
    } catch (error) {
      setSaveStatus("error");

      setErrorMessage(
        getErrorMessage(
          error,
          "Kuis tidak dapat dikumpulkan.",
        ),
      );
    }
  }

  function goToPreviousQuestion() {
    setCurrentQuestionIndex(
      (currentIndex) =>
        Math.max(
          0,
          currentIndex - 1,
        ),
    );

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  }

  function goToNextQuestion() {
    setCurrentQuestionIndex(
      (currentIndex) =>
        Math.min(
          attemptData.questions.length -
            1,
          currentIndex + 1,
        ),
    );

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  }

  if (
    errorMessage &&
    !attemptData
  ) {
    return (
      <section className="mx-auto max-w-xl px-5 py-16">
        <Alert>
          {errorMessage}
        </Alert>
      </section>
    );
  }

  if (
    !attemptData ||
    !currentQuestion
  ) {
    return <Spinner />;
  }

  const questionCount =
    attemptData.questions.length;

  const progressPercentage =
    ((currentQuestionIndex + 1) /
      questionCount) *
    100;

  return (
    <section className="mx-auto min-h-[75vh] max-w-3xl px-5 py-7">
      <div className="mb-4 flex items-center justify-between rounded-2xl bg-white/90 px-5 py-4 shadow-lg shadow-blue-100">
        <div>
          <p className="text-xs font-bold tracking-wider text-slate-400 uppercase">
            Kemajuan
          </p>

          <p className="font-black text-slate-900">
            Soal{" "}
            {currentQuestionIndex + 1}
            {" "}dari{" "}
            {questionCount}
          </p>
        </div>

        <Timer
          secondsRemaining={
            secondsRemaining
          }
        />
      </div>

      <div className="mb-5 h-3 overflow-hidden rounded-full bg-white shadow-sm">
        <div
          className="h-full rounded-full bg-gradient-to-r from-violet-600 to-cyan-500 transition-all duration-300"
          style={{
            width: `${progressPercentage}%`,
          }}
        />
      </div>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm font-bold text-violet-600">
            {getQuestionInstruction(
              currentQuestion.question_type,
            )}
          </p>

          <p className="rounded-full bg-violet-50 px-3 py-1 text-sm font-black text-violet-700">
            {currentQuestion.marks} poin
          </p>
        </div>

        <h1 className="mt-4 text-2xl leading-9 font-black text-slate-900">
          {
            currentQuestion.question_text
          }
        </h1>

        {currentQuestion.image_url && (
          <img
            src={
              currentQuestion.image_url
            }
            alt={
              currentQuestion.image_alt_text ||
              "Gambar soal"
            }
            className="mt-5 max-h-72 w-full rounded-2xl object-contain"
          />
        )}

        <div className="mt-7">
          <QuestionAnswer
            key={currentQuestion.id}
            question={
              currentQuestion
            }
            onSave={(answerBody) =>
              saveQuestionAnswer(
                currentQuestion,
                answerBody,
              )
            }
          />
        </div>

        <SaveIndicator
          status={saveStatus}
        />

        {errorMessage && (
          <div className="mt-4">
            <Alert>
              {errorMessage}
            </Alert>
          </div>
        )}

        <div className="mt-8 flex flex-col gap-3 sm:flex-row">
          <Button
            type="button"
            variant="secondary"
            disabled={
              currentQuestionIndex === 0
            }
            onClick={
              goToPreviousQuestion
            }
            className="flex-1"
          >
            <ChevronLeft size={20} />
            Sebelumnya
          </Button>

          {currentQuestionIndex <
          questionCount - 1 ? (
            <Button
              type="button"
              onClick={
                goToNextQuestion
              }
              className="flex-1"
            >
              Berikutnya
              <ChevronRight
                size={20}
              />
            </Button>
          ) : (
            <Button
              type="button"
              variant="success"
              loading={
                saveStatus ===
                "submitting"
              }
              onClick={
                handleSubmitQuiz
              }
              className="flex-1"
            >
              Kirim Jawaban
            </Button>
          )}
        </div>
      </Card>
    </section>
  );
}


function QuestionAnswer({
  question,
  onSave,
}) {
  const type =
    question.question_type;

  if (
    type === "SINGLE_CHOICE" ||
    type === "TRUE_FALSE"
  ) {
    return (
      <SingleChoiceAnswer
        question={question}
        onSave={onSave}
      />
    );
  }

  if (
    type === "MULTIPLE_CHOICE"
  ) {
    return (
      <MultipleChoiceAnswer
        question={question}
        onSave={onSave}
      />
    );
  }

  if (type === "NUMERIC") {
    return (
      <InputAnswer
        initialValue={
          question.numeric_answer ??
          ""
        }
        inputMode="decimal"
        placeholder="Masukkan jawaban angka"
        onSave={(value) =>
          onSave({
            numeric_answer:
              Number(value),
          })
        }
      />
    );
  }

  if (
    type === "SHORT_TEXT" ||
    type === "FILL_BLANK"
  ) {
    return (
      <InputAnswer
        initialValue={
          question.text_answer ??
          ""
        }
        placeholder="Ketik jawabanmu"
        onSave={(value) =>
          onSave({
            text_answer: value,
          })
        }
      />
    );
  }

  if (type === "ORDERING") {
    return (
      <OrderingAnswer
        question={question}
        onSave={onSave}
      />
    );
  }

  if (type === "MATCHING") {
    return (
      <MatchingAnswer
        question={question}
        onSave={onSave}
      />
    );
  }

  return (
    <Alert>
      Jenis pertanyaan ini
      belum didukung.
    </Alert>
  );
}


function SingleChoiceAnswer({
  question,
  onSave,
}) {
  const selectedIds =
    question.selected_option_ids ||
    [];

  return (
    <div className="grid gap-3">
      {question.answer_options.map(
        (option, index) => {
          const selected =
            selectedIds.includes(
              option.id,
            );

          return (
            <button
              key={option.id}
              type="button"
              onClick={() =>
                onSave({
                  selected_option_ids:
                    [option.id],
                })
              }
              className={[
                "flex min-h-16 w-full",
                "items-center gap-4",
                "rounded-2xl border-2",
                "p-4 text-left",
                "font-bold transition",
                "active:scale-[0.99]",
                selected
                  ? "border-violet-500 bg-violet-50 text-violet-900 shadow-md shadow-violet-100"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:border-violet-300 hover:bg-violet-50/50",
              ].join(" ")}
            >
              <span
                className={[
                  "grid h-9 w-9 shrink-0",
                  "place-items-center",
                  "rounded-full border-2",
                  "font-black",
                  selected
                    ? "border-violet-600 bg-violet-600 text-white"
                    : "border-slate-300 bg-white text-slate-500",
                ].join(" ")}
              >
                {selected ? (
                  <Check size={18} />
                ) : (
                  getLetter(index)
                )}
              </span>

              <span className="flex-1">
                {
                  option.option_text
                }
              </span>
            </button>
          );
        },
      )}
    </div>
  );
}


function MultipleChoiceAnswer({
  question,
  onSave,
}) {
  const selectedIds =
    question.selected_option_ids ||
    [];

  function toggleOption(
    optionId,
  ) {
    const nextSelectedIds =
      selectedIds.includes(optionId)
        ? selectedIds.filter(
            (id) =>
              id !== optionId,
          )
        : [
            ...selectedIds,
            optionId,
          ];

    /*
     * The backend requires at
     * least one selected option.
     */
    if (
      nextSelectedIds.length ===
      0
    ) {
      return;
    }

    onSave({
      selected_option_ids:
        nextSelectedIds,
    });
  }

  return (
    <div className="grid gap-3">
      {question.answer_options.map(
        (option, index) => {
          const selected =
            selectedIds.includes(
              option.id,
            );

          return (
            <button
              key={option.id}
              type="button"
              onClick={() =>
                toggleOption(
                  option.id,
                )
              }
              className={[
                "flex min-h-16 w-full",
                "items-center gap-4",
                "rounded-2xl border-2",
                "p-4 text-left",
                "font-bold transition",
                "active:scale-[0.99]",
                selected
                  ? "border-violet-500 bg-violet-50 text-violet-900 shadow-md shadow-violet-100"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:border-violet-300",
              ].join(" ")}
            >
              <span
                className={[
                  "grid h-9 w-9 shrink-0",
                  "place-items-center",
                  "rounded-xl border-2",
                  "font-black",
                  selected
                    ? "border-violet-600 bg-violet-600 text-white"
                    : "border-slate-300 bg-white text-slate-500",
                ].join(" ")}
              >
                {selected ? (
                  <Check size={18} />
                ) : (
                  getLetter(index)
                )}
              </span>

              <span className="flex-1">
                {
                  option.option_text
                }
              </span>
            </button>
          );
        },
      )}
    </div>
  );
}


function InputAnswer({
  initialValue,
  inputMode,
  placeholder,
  onSave,
}) {
  const [value, setValue] =
    useState(initialValue);

  function handleSave() {
    const normalizedValue =
      String(value).trim();

    if (!normalizedValue) {
      return;
    }

    onSave(normalizedValue);
  }

  return (
    <div className="flex flex-col gap-3 sm:flex-row">
      <input
        type="text"
        inputMode={inputMode}
        value={value}
        onChange={(event) =>
          setValue(
            event.target.value,
          )
        }
        onKeyDown={(event) => {
          if (
            event.key === "Enter"
          ) {
            event.preventDefault();
            handleSave();
          }
        }}
        placeholder={placeholder}
        className="h-16 min-w-0 flex-1 rounded-2xl border-2 border-slate-200 bg-slate-50 px-5 text-lg font-bold outline-none transition focus:border-violet-500 focus:ring-4 focus:ring-violet-100"
      />

      <Button
        type="button"
        onClick={handleSave}
        disabled={
          !String(value).trim()
        }
        className="sm:px-8"
      >
        Simpan
      </Button>
    </div>
  );
}


function OrderingAnswer({
  question,
  onSave,
}) {
  const [items, setItems] =
    useState(
      question.structured_answer ||
        question.ordering_items ||
        [],
    );

  function moveItem(
    index,
    direction,
  ) {
    const destinationIndex =
      index + direction;

    if (
      destinationIndex < 0 ||
      destinationIndex >=
        items.length
    ) {
      return;
    }

    const reorderedItems = [
      ...items,
    ];

    [
      reorderedItems[index],
      reorderedItems[
        destinationIndex
      ],
    ] = [
      reorderedItems[
        destinationIndex
      ],
      reorderedItems[index],
    ];

    setItems(reorderedItems);

    onSave({
      structured_answer:
        reorderedItems,
    });
  }

  return (
    <div className="space-y-3">
      {items.map(
        (item, index) => (
          <div
            key={`${item}-${index}`}
            className="flex items-center gap-3 rounded-2xl bg-slate-50 p-4"
          >
            <span className="grid h-9 w-9 place-items-center rounded-full bg-violet-100 font-black text-violet-700">
              {index + 1}
            </span>

            <span className="flex-1 font-bold">
              {item}
            </span>

            <button
              type="button"
              aria-label="Geser ke atas"
              disabled={index === 0}
              onClick={() =>
                moveItem(
                  index,
                  -1,
                )
              }
              className="rounded-lg bg-white px-3 py-2 font-black shadow-sm disabled:opacity-30"
            >
              ↑
            </button>

            <button
              type="button"
              aria-label="Geser ke bawah"
              disabled={
                index ===
                items.length - 1
              }
              onClick={() =>
                moveItem(index, 1)
              }
              className="rounded-lg bg-white px-3 py-2 font-black shadow-sm disabled:opacity-30"
            >
              ↓
            </button>
          </div>
        ),
      )}
    </div>
  );
}


function MatchingAnswer({
  question,
  onSave,
}) {
  const initialPairs =
    question.structured_answer ||
    question.matching_left_items.map(
      (item) => ({
        left: item.text,
        right: "",
      }),
    );

  const [pairs, setPairs] =
    useState(initialPairs);

  function updatePair(
    index,
    rightValue,
  ) {
    const updatedPairs =
      pairs.map(
        (pair, pairIndex) =>
          pairIndex === index
            ? {
                ...pair,
                right:
                  rightValue,
              }
            : pair,
      );

    setPairs(updatedPairs);

    const allPairsCompleted =
      updatedPairs.every(
        (pair) => pair.right,
      );

    if (allPairsCompleted) {
      onSave({
        structured_answer:
          updatedPairs,
      });
    }
  }

  return (
    <div className="space-y-3">
      {pairs.map(
        (pair, index) => (
          <div
            key={`${pair.left}-${index}`}
            className="grid gap-3 rounded-2xl bg-slate-50 p-4 sm:grid-cols-2 sm:items-center"
          >
            <div className="font-bold text-slate-800">
              {pair.left}
            </div>

            <select
              value={pair.right}
              onChange={(event) =>
                updatePair(
                  index,
                  event.target.value,
                )
              }
              className="h-13 rounded-xl border-2 border-slate-200 bg-white px-3 font-semibold outline-none focus:border-violet-500"
            >
              <option value="">
                Pilih pasangan
              </option>

              {question.matching_right_items.map(
                (item) => (
                  <option
                    key={item.id}
                    value={
                      item.text
                    }
                  >
                    {item.text}
                  </option>
                ),
              )}
            </select>
          </div>
        ),
      )}
    </div>
  );
}


function Timer({
  secondsRemaining,
}) {
  const urgent =
    secondsRemaining < 30;

  const warning =
    secondsRemaining < 120 &&
    !urgent;

  return (
    <div
      className={[
        "flex items-center gap-2",
        "rounded-xl px-4 py-2",
        "font-black",
        urgent
          ? "bg-red-50 text-red-600"
          : warning
            ? "bg-orange-50 text-orange-600"
            : "bg-violet-50 text-violet-700",
      ].join(" ")}
    >
      <Clock3 size={20} />

      {formatTime(
        secondsRemaining,
      )}
    </div>
  );
}


function SaveIndicator({
  status,
}) {
  if (status === "saving") {
    return (
      <div className="mt-4 flex items-center gap-2 text-sm font-bold text-violet-600">
        <LoaderCircle
          className="animate-spin"
          size={17}
        />

        Menyimpan jawaban...
      </div>
    );
  }

  if (status === "saved") {
    return (
      <div className="mt-4 flex items-center gap-2 text-sm font-bold text-emerald-600">
        <Check size={18} />

        Jawaban tersimpan
      </div>
    );
  }

  return null;
}


function getQuestionInstruction(
  type,
) {
  const instructions = {
    SINGLE_CHOICE:
      "Pilih satu jawaban yang benar",

    MULTIPLE_CHOICE:
      "Pilih semua jawaban yang benar",

    TRUE_FALSE:
      "Pilih benar atau salah",

    NUMERIC:
      "Masukkan jawaban angka",

    SHORT_TEXT:
      "Masukkan jawaban singkat",

    FILL_BLANK:
      "Isi bagian yang kosong",

    MATCHING:
      "Cocokkan setiap pasangan",

    ORDERING:
      "Urutkan jawaban dengan benar",
  };

  return (
    instructions[type] || type
  );
}


function getLetter(index) {
  return String.fromCharCode(
    65 + index,
  );
}


function formatTime(seconds) {
  const minutes = Math.floor(
    seconds / 60,
  );

  const remainingSeconds =
    seconds % 60;

  return [
    String(minutes).padStart(
      2,
      "0",
    ),

    String(
      remainingSeconds,
    ).padStart(2, "0"),
  ].join(":");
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


export default QuizPage;