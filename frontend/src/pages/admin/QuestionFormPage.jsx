import {
  ImagePlus,
  Plus,
  Trash2,
  Upload,
} from "lucide-react";
import {
  useEffect,
  useState,
} from "react";
import {
  useLocation,
  useNavigate,
  useParams,
} from "react-router-dom";

import { admin } from "../../api";
import {
  Alert,
  Button,
  Card,
  Field,
  Spinner,
} from "../../components/UI";

const QUESTION_TYPES = [
  ["SINGLE_CHOICE", "Pilihan Tunggal"],
  ["MULTIPLE_CHOICE", "Pilihan Lebih dari Satu"],
  ["TRUE_FALSE", "Benar atau Salah"],
  ["NUMERIC", "Jawaban Angka"],
  ["SHORT_TEXT", "Jawaban Singkat"],
  ["FILL_BLANK", "Isi Bagian Kosong"],
  ["MATCHING", "Mencocokkan"],
  ["ORDERING", "Mengurutkan"],
  ["IMAGE_SINGLE_CHOICE", "Pilihan Gambar Tunggal"],
  [
    "IMAGE_MULTIPLE_CHOICE",
    "Pilihan Gambar Lebih dari Satu",
  ],
];

const IMAGE_TYPES = [
  "IMAGE_SINGLE_CHOICE",
  "IMAGE_MULTIPLE_CHOICE",
];

const OPTION_TYPES = [
  "SINGLE_CHOICE",
  "MULTIPLE_CHOICE",
  "TRUE_FALSE",
  ...IMAGE_TYPES,
];

const MULTIPLE_TYPES = [
  "MULTIPLE_CHOICE",
  "IMAGE_MULTIPLE_CHOICE",
];

const TEXT_TYPES = [
  "SHORT_TEXT",
  "FILL_BLANK",
];

function createDefaultOptions(type) {
  if (type === "TRUE_FALSE") {
    return [
      {
        option_text: "Benar",
        image_url: "",
        image_alt_text: "",
        is_correct: true,
      },
      {
        option_text: "Salah",
        image_url: "",
        image_alt_text: "",
        is_correct: false,
      },
    ];
  }

  return Array.from(
    { length: 4 },
    (_unused, index) => ({
      option_text: "",
      image_url: "",
      image_alt_text: "",
      is_correct: index === 0,
    }),
  );
}

function createDefaultPairs() {
  return [
    { left: "", right: "" },
    { left: "", right: "" },
  ];
}

function createDefaultItems() {
  return ["", ""];
}

function getInitialPairs(question) {
  const pairs =
    question?.structured_config?.pairs;

  if (
    Array.isArray(pairs) &&
    pairs.length >= 2
  ) {
    return pairs.map((pair) => ({
      left: pair.left,
      right: pair.right,
    }));
  }

  return createDefaultPairs();
}

function getInitialItems(question) {
  const items =
    question?.structured_config
      ?.correct_order;

  if (
    Array.isArray(items) &&
    items.length >= 2
  ) {
    return [...items];
  }

  return createDefaultItems();
}

function QuestionFormPage() {
  const {
    quizId: routeQuizId,
    questionId,
  } = useParams();

  const location = useLocation();
  const navigate = useNavigate();

  const stateQuestion =
    location.state?.question || null;

  const stateQuizId =
    location.state?.quizId || null;

  const isEditing = Boolean(questionId);

  const [actualQuizId, setActualQuizId] =
    useState(
      routeQuizId ||
        stateQuizId ||
        stateQuestion?.quiz_id ||
        null,
    );

  const [loadingQuestion, setLoadingQuestion] =
    useState(
      isEditing && !stateQuestion,
    );

  const [type, setType] = useState(
    stateQuestion?.question_type ||
      "SINGLE_CHOICE",
  );

  const [text, setText] = useState(
    stateQuestion?.question_text || "",
  );

  const [marks, setMarks] = useState(
    stateQuestion?.marks || 1,
  );

  const [explanation, setExplanation] =
    useState(
      stateQuestion?.explanation || "",
    );

  const [required, setRequired] = useState(
    stateQuestion?.is_required ?? true,
  );

  const [options, setOptions] = useState(
    stateQuestion?.answer_options?.length
      ? stateQuestion.answer_options.map(
          (option) => ({
            option_text:
              option.option_text || "",
            image_url:
              option.image_url || "",
            image_alt_text:
              option.image_alt_text || "",
            is_correct:
              option.is_correct,
          }),
        )
      : createDefaultOptions(
          stateQuestion?.question_type ||
            "SINGLE_CHOICE",
        ),
  );

  const [mainUrl, setMainUrl] = useState(
    stateQuestion?.image_url || "",
  );

  const [mainAlt, setMainAlt] = useState(
    stateQuestion?.image_alt_text || "",
  );

  const [numeric, setNumeric] = useState(
    stateQuestion?.numeric_answer
      ?.correct_value ?? "",
  );

  const [tolerance, setTolerance] =
    useState(
      stateQuestion?.numeric_answer
        ?.tolerance ?? 0,
    );

  const [accepted, setAccepted] = useState(
    stateQuestion?.accepted_text_answers
      ?.map(
        (answer) =>
          answer.accepted_answer,
      )
      .join(", ") || "",
  );

  const [pairs, setPairs] = useState(
    getInitialPairs(stateQuestion),
  );

  const [items, setItems] = useState(
    getInitialItems(stateQuestion),
  );

  const [uploading, setUploading] =
    useState("");

  const [error, setError] =
    useState("");

  const [saving, setSaving] =
    useState(false);

  const imageType =
    IMAGE_TYPES.includes(type);

  useEffect(() => {
    if (
      !isEditing ||
      stateQuestion
    ) {
      return;
    }

    async function loadQuestion() {
      try {
        const question =
          await admin.question(
            questionId,
          );

        applyQuestion(question);
      } catch (loadError) {
        setError(
          getErrorMessage(
            loadError,
            "Soal tidak dapat dimuat.",
          ),
        );
      } finally {
        setLoadingQuestion(false);
      }
    }

    loadQuestion();
  }, [
    isEditing,
    questionId,
    stateQuestion,
  ]);

  function applyQuestion(question) {
    setActualQuizId(question.quiz_id);
    setType(question.question_type);
    setText(question.question_text);
    setMarks(question.marks);
    setExplanation(
      question.explanation || "",
    );
    setRequired(question.is_required);
    setMainUrl(question.image_url || "");
    setMainAlt(
      question.image_alt_text || "",
    );
    setNumeric(
      question.numeric_answer
        ?.correct_value ?? "",
    );
    setTolerance(
      question.numeric_answer
        ?.tolerance ?? 0,
    );
    setAccepted(
      question.accepted_text_answers
        ?.map(
          (answer) =>
            answer.accepted_answer,
        )
        .join(", ") || "",
    );
    setPairs(getInitialPairs(question));
    setItems(getInitialItems(question));
    setOptions(
      question.answer_options?.length
        ? question.answer_options.map(
            (option) => ({
              option_text:
                option.option_text || "",
              image_url:
                option.image_url || "",
              image_alt_text:
                option.image_alt_text || "",
              is_correct:
                option.is_correct,
            }),
          )
        : createDefaultOptions(
            question.question_type,
          ),
    );
  }

  function updateOption(
    index,
    field,
    value,
  ) {
    setOptions((currentOptions) =>
      currentOptions.map(
        (option, optionIndex) =>
          optionIndex === index
            ? {
                ...option,
                [field]: value,
              }
            : option,
      ),
    );
  }

  function changeType(nextType) {
    setType(nextType);
    setError("");

    if (
      OPTION_TYPES.includes(nextType)
    ) {
      setOptions(
        createDefaultOptions(nextType),
      );
    }

    if (nextType === "MATCHING") {
      setPairs(createDefaultPairs());
    }

    if (nextType === "ORDERING") {
      setItems(createDefaultItems());
    }

    if (
      !IMAGE_TYPES.includes(nextType)
    ) {
      setMainUrl("");
      setMainAlt("");
    }
  }

  async function uploadImage(
    file,
    target,
    optionIndex = null,
  ) {
    if (!file) {
      return;
    }

    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp",
    ];

    if (
      !allowedTypes.includes(file.type)
    ) {
      setError(
        "Gunakan gambar JPG, PNG, atau WebP.",
      );
      return;
    }

    if (
      file.size >
      5 * 1024 * 1024
    ) {
      setError(
        "Ukuran gambar maksimal adalah 5 MB.",
      );
      return;
    }

    setUploading(target);
    setError("");

    try {
      const result =
        await admin.uploadQuestionImage(
          file,
        );

      if (target === "main") {
        setMainUrl(result.image_url);
      } else {
        updateOption(
          optionIndex,
          "image_url",
          result.image_url,
        );
      }
    } catch (uploadError) {
      setError(
        getErrorMessage(
          uploadError,
          "Gambar tidak dapat diunggah.",
        ),
      );
    } finally {
      setUploading("");
    }
  }

  function buildRequestBody() {
    const requestBody = {
      question_type: type,
      question_text: text.trim(),
      marks: Number(marks),
      explanation:
        explanation.trim() || null,
      image_url:
        imageType && mainUrl
          ? mainUrl
          : null,
      image_alt_text:
        imageType &&
        mainUrl &&
        mainAlt.trim()
          ? mainAlt.trim()
          : null,
      is_required: required,
    };

    if (OPTION_TYPES.includes(type)) {
      requestBody.options =
        options.map((option) => ({
          option_text:
            option.option_text.trim()
              ? option.option_text.trim()
              : null,
          image_url:
            imageType &&
            option.image_url
              ? option.image_url
              : null,
          image_alt_text:
            imageType &&
            option.image_url &&
            option.image_alt_text.trim()
              ? option.image_alt_text.trim()
              : null,
          is_correct:
            option.is_correct,
        }));
    }

    if (type === "NUMERIC") {
      requestBody.numeric_answer = {
        correct_value: Number(numeric),
        tolerance: Number(tolerance),
      };
    }

    if (TEXT_TYPES.includes(type)) {
      requestBody.accepted_text_answers =
        accepted
          .split(",")
          .map((answer) =>
            answer.trim(),
          )
          .filter(Boolean);
    }

    if (type === "MATCHING") {
      requestBody.matching_pairs =
        pairs.map((pair) => ({
          left: pair.left.trim(),
          right: pair.right.trim(),
        }));
    }

    if (type === "ORDERING") {
      requestBody.ordering_items =
        items
          .map((item) =>
            item.trim(),
          )
          .filter(Boolean);
    }

    return requestBody;
  }

  async function submit(event) {
    event.preventDefault();

    if (!actualQuizId) {
      setError(
        "ID kuis tidak ditemukan.",
      );
      return;
    }

    setSaving(true);
    setError("");

    try {
      const requestBody =
        buildRequestBody();

      if (isEditing) {
        await admin.updateQuestion(
          questionId,
          requestBody,
        );
      } else {
        await admin.addQuestion(
          actualQuizId,
          requestBody,
        );
      }

      navigate(
        `/admin/quizzes/${actualQuizId}`,
      );
    } catch (submitError) {
      setError(
        getErrorMessage(
          submitError,
          "Soal tidak dapat disimpan.",
        ),
      );
    } finally {
      setSaving(false);
    }
  }

  if (loadingQuestion) {
    return <Spinner />;
  }

  return (
    <>
      <h1 className="text-3xl font-black">
        {isEditing
          ? "Edit Soal"
          : "Tambah Soal"}
      </h1>

      <p className="text-slate-500">
        Gambar hanya tersedia pada
        jenis soal berbasis gambar.
      </p>

      <Card className="mt-6 max-w-4xl">
        <form
          onSubmit={submit}
          className="space-y-6"
        >
          <label className="block">
            <b className="mb-2 block">
              Jenis Soal
            </b>

            <select
              value={type}
              onChange={(event) =>
                changeType(
                  event.target.value,
                )
              }
              className="h-13 w-full rounded-xl border-2 border-slate-200 bg-slate-50 px-4"
            >
              {QUESTION_TYPES.map(
                ([value, label]) => (
                  <option
                    key={value}
                    value={value}
                  >
                    {label}
                  </option>
                ),
              )}
            </select>
          </label>

          <Field
            label="Pertanyaan"
            value={text}
            onChange={(event) =>
              setText(
                event.target.value,
              )
            }
            required
          />

          {imageType && (
            <ImageBox
              title="Gambar Utama Soal (opsional)"
              url={mainUrl}
              alt={mainAlt}
              uploading={
                uploading === "main"
              }
              onUpload={(file) =>
                uploadImage(
                  file,
                  "main",
                )
              }
              onAlt={setMainAlt}
              onRemove={() => {
                setMainUrl("");
                setMainAlt("");
              }}
            />
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <Field
              label="Poin"
              type="number"
              min="1"
              max="100"
              value={marks}
              onChange={(event) =>
                setMarks(
                  event.target.value,
                )
              }
              required
            />

            <label className="flex items-center gap-3 rounded-xl border-2 border-slate-200 p-4">
              <input
                type="checkbox"
                checked={required}
                onChange={(event) =>
                  setRequired(
                    event.target.checked,
                  )
                }
              />

              Jawaban wajib diisi
            </label>
          </div>

          <label className="block">
            <b>Penjelasan</b>

            <textarea
              value={explanation}
              onChange={(event) =>
                setExplanation(
                  event.target.value,
                )
              }
              className="mt-2 min-h-24 w-full rounded-xl border-2 border-slate-200 p-3"
            />
          </label>

          {OPTION_TYPES.includes(type) && (
            <OptionEditor
              type={type}
              options={options}
              imageType={imageType}
              uploading={uploading}
              setOptions={setOptions}
              updateOption={updateOption}
              uploadImage={uploadImage}
            />
          )}

          {type === "NUMERIC" && (
            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                label="Jawaban Angka"
                type="number"
                step="any"
                value={numeric}
                onChange={(event) =>
                  setNumeric(
                    event.target.value,
                  )
                }
                required
              />

              <Field
                label="Toleransi"
                type="number"
                min="0"
                step="any"
                value={tolerance}
                onChange={(event) =>
                  setTolerance(
                    event.target.value,
                  )
                }
              />
            </div>
          )}

          {TEXT_TYPES.includes(type) && (
            <Field
              label="Jawaban diterima (pisahkan koma)"
              value={accepted}
              onChange={(event) =>
                setAccepted(
                  event.target.value,
                )
              }
              required
            />
          )}

          {type === "MATCHING" && (
            <MatchingEditor
              values={pairs}
              setValues={setPairs}
            />
          )}

          {type === "ORDERING" && (
            <OrderingEditor
              values={items}
              setValues={setItems}
            />
          )}

          {error && (
            <Alert>{error}</Alert>
          )}

          <div className="flex justify-end gap-3">
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                navigate(
                  actualQuizId
                    ? `/admin/quizzes/${actualQuizId}`
                    : "/admin/quizzes",
                )
              }
            >
              Batal
            </Button>

            <Button
              type="submit"
              loading={
                saving ||
                Boolean(uploading)
              }
              disabled={Boolean(uploading)}
            >
              Simpan Soal
            </Button>
          </div>
        </form>
      </Card>
    </>
  );
}

function OptionEditor({
  type,
  options,
  imageType,
  uploading,
  setOptions,
  updateOption,
  uploadImage,
}) {
  const multiple =
    MULTIPLE_TYPES.includes(type);

  return (
    <div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="font-black">
            Pilihan Jawaban
          </h2>

          <p className="text-sm text-slate-500">
            {imageType
              ? "Setiap pilihan boleh berupa teks, gambar, atau keduanya."
              : "Masukkan teks untuk setiap pilihan."}
          </p>
        </div>

        {type !== "TRUE_FALSE" &&
          options.length < 6 && (
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                setOptions([
                  ...options,
                  {
                    option_text: "",
                    image_url: "",
                    image_alt_text: "",
                    is_correct: false,
                  },
                ])
              }
            >
              <Plus size={18} />
              Tambah
            </Button>
          )}
      </div>

      <div
        className={[
          "mt-4 grid gap-4",
          imageType
            ? "md:grid-cols-2"
            : "",
        ].join(" ")}
      >
        {options.map(
          (option, index) => (
            <div
              key={index}
              className="rounded-2xl bg-slate-50 p-4"
            >
              <div className="flex items-center gap-3">
                <b className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-violet-100 text-violet-700">
                  {String.fromCharCode(
                    65 + index,
                  )}
                </b>

                <input
                  value={
                    option.option_text
                  }
                  disabled={
                    type === "TRUE_FALSE"
                  }
                  onChange={(event) =>
                    updateOption(
                      index,
                      "option_text",
                      event.target.value,
                    )
                  }
                  placeholder={
                    imageType
                      ? "Label opsional"
                      : "Teks pilihan"
                  }
                  className="h-12 min-w-0 flex-1 rounded-xl border-2 border-slate-200 px-3"
                />
              </div>

              {imageType && (
                <div className="mt-3">
                  <ImageBox
                    compact
                    title="Gambar Pilihan"
                    url={option.image_url}
                    alt={
                      option.image_alt_text
                    }
                    uploading={
                      uploading ===
                      `option-${index}`
                    }
                    onUpload={(file) =>
                      uploadImage(
                        file,
                        `option-${index}`,
                        index,
                      )
                    }
                    onAlt={(value) =>
                      updateOption(
                        index,
                        "image_alt_text",
                        value,
                      )
                    }
                    onRemove={() => {
                      updateOption(
                        index,
                        "image_url",
                        "",
                      );
                      updateOption(
                        index,
                        "image_alt_text",
                        "",
                      );
                    }}
                  />
                </div>
              )}

              <div className="mt-3 flex items-center justify-between">
                <label className="font-bold">
                  <input
                    className="mr-2"
                    type={
                      multiple
                        ? "checkbox"
                        : "radio"
                    }
                    name={
                      multiple
                        ? undefined
                        : "correct"
                    }
                    checked={
                      option.is_correct
                    }
                    onChange={(event) => {
                      if (multiple) {
                        updateOption(
                          index,
                          "is_correct",
                          event.target
                            .checked,
                        );
                      } else {
                        setOptions(
                          options.map(
                            (
                              currentOption,
                              currentIndex,
                            ) => ({
                              ...currentOption,
                              is_correct:
                                currentIndex ===
                                index,
                            }),
                          ),
                        );
                      }
                    }}
                  />

                  Benar
                </label>

                {type !== "TRUE_FALSE" &&
                  options.length > 2 && (
                    <button
                      type="button"
                      onClick={() =>
                        setOptions(
                          options.filter(
                            (
                              _option,
                              optionIndex,
                            ) =>
                              optionIndex !==
                              index,
                          ),
                        )
                      }
                      className="text-red-600"
                      aria-label={`Hapus pilihan ${
                        index + 1
                      }`}
                    >
                      <Trash2 />
                    </button>
                  )}
              </div>
            </div>
          ),
        )}
      </div>
    </div>
  );
}

function ImageBox({
  title,
  url,
  alt,
  uploading,
  onUpload,
  onAlt,
  onRemove,
  compact = false,
}) {
  function handleFileChange(event) {
    const file =
      event.target.files?.[0];

    if (file) {
      onUpload(file);
    }

    event.target.value = "";
  }

  return (
    <div
      className={[
        "rounded-2xl border-2",
        "border-dashed border-violet-200",
        "bg-violet-50/50",
        compact ? "p-3" : "p-5",
      ].join(" ")}
    >
      <h3 className="font-black">
        {title}
      </h3>

      {!url ? (
        <label className="mt-3 flex cursor-pointer flex-col items-center rounded-xl border-2 border-dashed border-violet-300 bg-white p-4 text-center transition hover:border-violet-500 hover:bg-violet-50">
          <Upload
            className={
              uploading
                ? "animate-pulse text-violet-400"
                : "text-violet-600"
            }
          />

          <b className="mt-2 text-violet-700">
            {uploading
              ? "Mengunggah..."
              : "Pilih Gambar"}
          </b>

          <span className="mt-1 text-xs text-slate-400">
            JPG, PNG, atau WebP,
            maksimal 5 MB
          </span>

          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            disabled={uploading}
            onChange={handleFileChange}
            className="hidden"
          />
        </label>
      ) : (
        <div className="mt-3">
          <div className="relative rounded-xl bg-white p-2">
            <img
              src={url}
              alt={
                alt ||
                "Pratinjau gambar"
              }
              className="max-h-56 w-full object-contain"
            />

            <button
              type="button"
              onClick={onRemove}
              className="absolute top-2 right-2 rounded-lg bg-red-600 p-2 text-white"
              aria-label="Hapus gambar"
            >
              <Trash2 size={17} />
            </button>
          </div>

          <label className="mt-3 block">
            <span className="mb-2 block text-sm font-bold text-slate-700">
              Deskripsi gambar{" "}
              <span className="font-medium text-slate-400">
                (opsional)
              </span>
            </span>

            <input
              type="text"
              value={alt}
              onChange={(event) =>
                onAlt(
                  event.target.value,
                )
              }
              placeholder="Contoh: Lingkaran berwarna biru"
              maxLength={500}
              className="h-12 w-full rounded-xl border-2 border-slate-200 px-3"
            />

            <span className="mt-1 block text-xs text-slate-400">
              Boleh dikosongkan.
            </span>
          </label>
        </div>
      )}
    </div>
  );
}

function MatchingEditor({
  values,
  setValues,
}) {
  return (
    <div className="space-y-3">
      <h2 className="font-black">
        Pasangan
      </h2>

      {values.map((pair, index) => (
        <div
          key={index}
          className="flex gap-2"
        >
          <input
            value={pair.left}
            onChange={(event) =>
              setValues(
                values.map(
                  (
                    currentPair,
                    pairIndex,
                  ) =>
                    pairIndex === index
                      ? {
                          ...currentPair,
                          left:
                            event.target
                              .value,
                        }
                      : currentPair,
                ),
              )
            }
            className="h-12 min-w-0 flex-1 rounded-xl border-2 px-3"
            placeholder="Kiri"
            required
          />

          <input
            value={pair.right}
            onChange={(event) =>
              setValues(
                values.map(
                  (
                    currentPair,
                    pairIndex,
                  ) =>
                    pairIndex === index
                      ? {
                          ...currentPair,
                          right:
                            event.target
                              .value,
                        }
                      : currentPair,
                ),
              )
            }
            className="h-12 min-w-0 flex-1 rounded-xl border-2 px-3"
            placeholder="Kanan"
            required
          />

          <button
            type="button"
            disabled={
              values.length <= 2
            }
            onClick={() =>
              setValues(
                values.filter(
                  (
                    _pair,
                    pairIndex,
                  ) =>
                    pairIndex !== index,
                ),
              )
            }
            aria-label={`Hapus pasangan ${
              index + 1
            }`}
          >
            <Trash2 className="text-red-600" />
          </button>
        </div>
      ))}

      <Button
        type="button"
        variant="secondary"
        onClick={() =>
          setValues([
            ...values,
            {
              left: "",
              right: "",
            },
          ])
        }
      >
        <Plus />
        Tambah
      </Button>
    </div>
  );
}

function OrderingEditor({
  values,
  setValues,
}) {
  return (
    <div className="space-y-3">
      <h2 className="font-black">
        Urutan yang benar
      </h2>

      {values.map((item, index) => (
        <div
          key={index}
          className="flex gap-2"
        >
          <input
            value={item}
            onChange={(event) =>
              setValues(
                values.map(
                  (
                    currentItem,
                    itemIndex,
                  ) =>
                    itemIndex === index
                      ? event.target.value
                      : currentItem,
                ),
              )
            }
            className="h-12 min-w-0 flex-1 rounded-xl border-2 px-3"
            required
          />

          <button
            type="button"
            disabled={
              values.length <= 2
            }
            onClick={() =>
              setValues(
                values.filter(
                  (
                    _item,
                    itemIndex,
                  ) =>
                    itemIndex !== index,
                ),
              )
            }
            aria-label={`Hapus item ${
              index + 1
            }`}
          >
            <Trash2 className="text-red-600" />
          </button>
        </div>
      ))}

      <Button
        type="button"
        variant="secondary"
        onClick={() =>
          setValues([
            ...values,
            "",
          ])
        }
      >
        <Plus />
        Tambah
      </Button>
    </div>
  );
}

function getErrorMessage(
  error,
  fallback,
) {
  if (
    typeof error?.message ===
    "string"
  ) {
    return error.message;
  }

  return fallback;
}

export default QuestionFormPage;
