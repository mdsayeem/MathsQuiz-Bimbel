import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { admin } from "../../api";
import { Alert, Button, Card, Field, Spinner } from "../../components/UI";

export default function QuizFormPage() {
  const { id } = useParams();
  const editing = Boolean(id);
  const navigate = useNavigate();
  const [form, setForm] = useState({ title: "", description: "", grade: 1, duration_minutes: 10, timer_mode: "OVERALL", passing_percentage: 60 });
  const [loading, setLoading] = useState(editing);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!editing) return;
    admin.quiz(id).then((quiz) => { setForm(quiz); setLoading(false); }).catch((e) => { setError(String(e.message)); setLoading(false); });
  }, [editing, id]);

  if (loading) return <Spinner />;

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      const body = {
        title: form.title,
        description: form.description || null,
        grade: Number(form.grade),
        duration_minutes: Number(form.duration_minutes || 10),
        timer_mode: form.timer_mode,
        passing_percentage: Number(form.passing_percentage),
      };
      const quiz = editing ? await admin.updateQuiz(id, body) : await admin.createQuiz(body);
      navigate(`/admin/quizzes/${quiz.id}`);
    } catch (e) {
      setError(typeof e?.message === "string" ? e.message : "Kuis tidak dapat disimpan.");
    }
  }

  return <>
    <h1 className="text-3xl font-black">{editing ? "Edit Kuis" : "Buat Kuis"}</h1>
    <Card className="mt-6 max-w-2xl">
      <form onSubmit={submit} className="space-y-5">
        <Field label="Judul" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
        <label className="block"><span className="mb-2 block text-sm font-extrabold">Deskripsi</span><textarea value={form.description || ""} onChange={(e) => setForm({ ...form, description: e.target.value })} className="min-h-28 w-full rounded-xl border-2 border-slate-200 bg-slate-50 p-4" /></label>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Kelas" type="number" min="1" max="6" value={form.grade} onChange={(e) => setForm({ ...form, grade: e.target.value })} />
          <Field label="Nilai lulus (%)" type="number" min="0" max="100" value={form.passing_percentage} onChange={(e) => setForm({ ...form, passing_percentage: e.target.value })} />
        </div>
        <label className="block"><span className="mb-2 block text-sm font-extrabold">Mode Timer</span><select value={form.timer_mode} onChange={(e) => setForm({ ...form, timer_mode: e.target.value })} className="h-13 w-full rounded-xl border-2 border-slate-200 bg-slate-50 px-4"><option value="OVERALL">Timer untuk seluruh kuis</option><option value="PER_QUESTION">Timer untuk setiap soal</option></select></label>
        {form.timer_mode === "OVERALL" ? <Field label="Durasi seluruh kuis (menit)" type="number" min="1" max="180" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} required /> : <p className="rounded-xl bg-violet-50 p-4 text-sm font-semibold text-violet-800">Durasi diatur pada masing-masing soal. Siswa tidak dapat kembali ke soal sebelumnya.</p>}
        {error && <Alert>{error}</Alert>}
        <Button>Simpan</Button>
      </form>
    </Card>
  </>;
}
