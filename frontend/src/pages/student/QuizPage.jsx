import { Check, ChevronLeft, ChevronRight, Clock3 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { student } from "../../api";
import { Alert, Button, Card, Spinner } from "../../components/UI";
import { read } from "../../utils/storage";

const IMAGE_TYPES = ["IMAGE_SINGLE_CHOICE", "IMAGE_MULTIPLE_CHOICE"];
const MULTI_TYPES = ["MULTIPLE_CHOICE", "IMAGE_MULTIPLE_CHOICE"];
const SINGLE_TYPES = ["SINGLE_CHOICE", "TRUE_FALSE", "IMAGE_SINGLE_CHOICE"];

export default function QuizPage() {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const active = read("activeAttempt");
  const [data, setData] = useState(null);
  const [index, setIndex] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [error, setError] = useState("");
  const [saveStatus, setSaveStatus] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const advancing = useRef(false);
  const pendingSave = useRef(Promise.resolve());

  useEffect(() => {
    if (!active) { navigate("/", { replace: true }); return; }
    student.load(attemptId, active.attemptToken).then((result) => {
      if (result.status !== "IN_PROGRESS") { navigate(`/attempt/${attemptId}/result`, { replace: true }); return; }
      setData(result);
    }).catch((e) => setError(message(e)));
  }, [attemptId]);

  useEffect(() => {
    if (!data) return;
    const serverOffset = new Date(data.server_time).getTime() - Date.now();
    const deadline = data.timer_mode === "PER_QUESTION" ? data.question_expires_at : data.expires_at;
    async function tick() {
      const left = Math.max(0, Math.floor((new Date(deadline).getTime() - (Date.now() + serverOffset)) / 1000));
      setSecondsLeft(left);
      if (left === 0 && !advancing.current) {
        advancing.current = true;
        await pendingSave.current.catch(() => {});
        if (data.timer_mode === "PER_QUESTION") await moveNext(true);
        else await finish(true);
      }
    }
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [data?.question_expires_at, data?.expires_at, data?.timer_mode]);

  if (error && !data) return <Alert>{error}</Alert>;
  if (!data) return <Spinner />;
  const perQuestion = data.timer_mode === "PER_QUESTION";
  const question = perQuestion ? data.questions[0] : data.questions[index];
  if (!question) return <Spinner />;

  function save(body) {
    const oldQuestion = question;
    setData((current) => ({ ...current, questions: current.questions.map((item) => item.id === question.id ? { ...item, ...body } : item) }));
    setSaveStatus("Menyimpan...");
    const promise = student.save(attemptId, question.id, active.attemptToken, body)
      .then(() => setSaveStatus("Tersimpan"))
      .catch((e) => {
        setData((current) => ({ ...current, questions: current.questions.map((item) => item.id === question.id ? oldQuestion : item) }));
        setError(message(e));
        setSaveStatus("");
        throw e;
      });
    pendingSave.current = promise;
    return promise;
  }

  async function moveNext(automatic = false) {
    if (advancing.current && !automatic) return;
    advancing.current = true;
    setSubmitting(true);
    setError("");
    try {
      await pendingSave.current.catch(() => {});
      const result = await student.nextQuestion(attemptId, active.attemptToken);
      if (result.completed) {
        navigate(`/attempt/${attemptId}/result`, { replace: true });
        return;
      }
      setData((current) => ({ ...current, current_question_order: result.current_question_order, question_started_at: result.question_started_at, question_expires_at: result.question_expires_at, server_time: result.server_time, questions: [result.question] }));
      setSaveStatus("");
    } catch (e) {
      setError(message(e));
    } finally {
      advancing.current = false;
      setSubmitting(false);
    }
  }

  async function finish(automatic = false) {
    if (submitting && !automatic) return;
    if (!automatic && !window.confirm("Kumpulkan jawaban?")) return;
    setSubmitting(true);
    setError("");
    try {
      await pendingSave.current;
      await student.submit(attemptId, active.attemptToken);
      navigate(`/attempt/${attemptId}/result`, { replace: true });
    } catch (e) {
      setError(message(e));
      advancing.current = false;
      setSubmitting(false);
    }
  }

  return <section className="mx-auto max-w-4xl px-5 py-7">
    <div className="mb-4 flex justify-between rounded-2xl bg-white p-4 font-black">
      <span>Soal {perQuestion ? data.current_question_order : index + 1}/{data.total_questions || data.questions.length}</span>
      <span className={secondsLeft < 30 ? "text-red-600" : "text-violet-700"}><Clock3 className="inline" /> {formatTime(secondsLeft)}</span>
    </div>
    {perQuestion && <p className="mb-4 rounded-xl bg-orange-50 p-3 text-center text-sm font-bold text-orange-700">Timer khusus soal. Soal sebelumnya tidak dapat dibuka kembali.</p>}
    <Card>
      {IMAGE_TYPES.includes(question.question_type) && question.image_url && <img src={question.image_url} alt={question.image_alt_text || "Gambar soal"} className="mb-5 max-h-80 w-full rounded-2xl object-contain" />}
      <p className="text-sm font-bold text-violet-600">{questionLabel(question.question_type)} · {question.marks} poin</p>
      <h1 className="mt-3 text-2xl font-black">{question.question_text}</h1>
      <div className="mt-6"><Answer question={question} save={save} disabled={submitting} /></div>
      {saveStatus && <p className="mt-3 font-bold text-emerald-600">{saveStatus}</p>}
      {error && <div className="mt-3"><Alert>{error}</Alert></div>}
      <div className="mt-7 flex gap-3">
        {!perQuestion && <Button variant="secondary" disabled={!index || submitting} onClick={() => setIndex(index - 1)} className="flex-1"><ChevronLeft />Sebelumnya</Button>}
        {perQuestion ? (
          <Button onClick={() => moveNext(false)} loading={submitting} disabled={submitting || saveStatus === "Menyimpan..."} className="flex-1">{data.current_question_order >= data.total_questions ? "Selesai" : "Soal Berikutnya"}<ChevronRight /></Button>
        ) : index < data.questions.length - 1 ? (
          <Button onClick={() => setIndex(index + 1)} disabled={submitting} className="flex-1">Berikutnya<ChevronRight /></Button>
        ) : (
          <Button variant="success" onClick={() => finish(false)} loading={submitting} disabled={submitting || saveStatus === "Menyimpan..."} className="flex-1">Kirim</Button>
        )}
      </div>
    </Card>
  </section>;
}

function Answer({ question, save, disabled }) {
  if (SINGLE_TYPES.includes(question.question_type) || MULTI_TYPES.includes(question.question_type)) return <OptionCards question={question} save={save} disabled={disabled} />;
  if (question.question_type === "NUMERIC") return <Entry value={question.numeric_answer ?? ""} onSave={(value) => save({ numeric_answer: Number(value) })} disabled={disabled} />;
  if (["SHORT_TEXT", "FILL_BLANK"].includes(question.question_type)) return <Entry value={question.text_answer ?? ""} onSave={(value) => save({ text_answer: value })} disabled={disabled} />;
  if (question.question_type === "ORDERING") return <Ordering question={question} save={save} disabled={disabled} />;
  if (question.question_type === "MATCHING") return <Matching question={question} save={save} disabled={disabled} />;
  return null;
}

function OptionCards({ question, save, disabled }) {
  const image = IMAGE_TYPES.includes(question.question_type);
  const multiple = MULTI_TYPES.includes(question.question_type);
  const selected = question.selected_option_ids || [];
  function choose(id) {
    if (disabled) return;
    const ids = multiple ? (selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id]) : [id];
    if (ids.length) save({ selected_option_ids: ids });
  }
  return <div className={`grid gap-4 ${image ? "sm:grid-cols-2" : ""}`}>{question.answer_options.map((option, index) => {
    const active = selected.includes(option.id);
    return <button type="button" disabled={disabled} key={option.id} onClick={() => choose(option.id)} className={`overflow-hidden rounded-2xl border-2 text-left transition ${active ? "border-violet-600 bg-violet-50 shadow-lg" : "border-slate-200 bg-white"}`}>
      {image && option.image_url && <img src={option.image_url} alt={option.image_alt_text || option.option_text || `Pilihan ${index + 1}`} className="h-48 w-full bg-slate-50 object-contain p-2" />}
      <div className="flex items-center gap-3 p-4"><span className={`grid h-9 w-9 place-items-center rounded-full font-black ${active ? "bg-violet-600 text-white" : "bg-slate-100"}`}>{active ? <Check /> : String.fromCharCode(65 + index)}</span><span className="font-bold">{option.option_text || option.image_alt_text || `Pilihan ${index + 1}`}</span></div>
    </button>;
  })}</div>;
}

function Entry({ value, onSave, disabled }) { const [current, setCurrent] = useState(value); return <div className="flex gap-2"><input disabled={disabled} value={current} onChange={(e) => setCurrent(e.target.value)} className="h-13 flex-1 rounded-xl border-2 px-4" /><Button type="button" disabled={disabled} onClick={() => onSave(current)}>Simpan</Button></div>; }
function Ordering({ question, save, disabled }) { const [items, setItems] = useState(question.structured_answer || question.ordering_items); function move(index, direction) { if (disabled) return; const next = [...items], destination = index + direction; if (destination < 0 || destination >= next.length) return; [next[index], next[destination]] = [next[destination], next[index]]; setItems(next); save({ structured_answer: next }); } return <div>{items.map((item, index) => <div key={index} className="mb-2 flex rounded-xl bg-slate-50 p-3"><b className="flex-1">{index + 1}. {item}</b><button type="button" disabled={disabled} onClick={() => move(index, -1)}>↑</button><button type="button" disabled={disabled} className="ml-4" onClick={() => move(index, 1)}>↓</button></div>)}</div>; }
function Matching({ question, save, disabled }) { const [pairs, setPairs] = useState(question.structured_answer || question.matching_left_items.map((item) => ({ left: item.text, right: "" }))); function change(index, value) { if (disabled) return; const next = pairs.map((pair, pairIndex) => pairIndex === index ? { ...pair, right: value } : pair); setPairs(next); if (next.every((pair) => pair.right)) save({ structured_answer: next }); } return <div>{pairs.map((pair, index) => <div key={index} className="mb-3 grid gap-2 rounded-xl bg-slate-50 p-3 sm:grid-cols-2"><b>{pair.left}</b><select disabled={disabled} value={pair.right} onChange={(e) => change(index, e.target.value)}><option value="">Pilih</option>{question.matching_right_items.map((item) => <option key={item.id}>{item.text}</option>)}</select></div>)}</div>; }
function questionLabel(type) { return ({ IMAGE_SINGLE_CHOICE: "Pilih satu gambar", IMAGE_MULTIPLE_CHOICE: "Pilih semua gambar benar", SINGLE_CHOICE: "Pilih satu jawaban", MULTIPLE_CHOICE: "Pilih semua jawaban benar", TRUE_FALSE: "Benar atau salah", NUMERIC: "Jawaban angka", SHORT_TEXT: "Jawaban singkat", FILL_BLANK: "Isi bagian kosong", MATCHING: "Pasangkan", ORDERING: "Urutkan" })[type] || type; }
function formatTime(seconds) { return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`; }
function message(error) { return typeof error?.message === "string" ? error.message : "Tidak dapat terhubung ke server."; }
