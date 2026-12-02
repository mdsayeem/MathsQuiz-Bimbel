import { ArrowLeft, CheckCircle2, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { admin } from "../../api";
import { Alert, Button, Card, Spinner } from "../../components/UI";

export default function AttemptDetailPage(){
 const {id}=useParams(); const navigate=useNavigate(); const [data,setData]=useState(null); const [error,setError]=useState("");
 useEffect(()=>{let active=true;async function load(){try{const result=await admin.attempt(id);if(active)setData(result)}catch(e){if(active)setError(typeof e?.message==="string"?e.message:"Detail hasil tidak dapat dimuat.")}}load();return()=>{active=false}},[id]);
 if(error)return <><Back onClick={()=>navigate(-1)}/><div className="mt-5"><Alert>{error}</Alert></div></>;
 if(!data)return <><Back onClick={()=>navigate(-1)}/><Spinner/></>;
 return <><Back onClick={()=>navigate(`/admin/quizzes/${data.quiz_id}/results`)}/><div className="mt-5"><h1 className="text-3xl font-black">{data.student_name}</h1><p className="mt-1 text-slate-500">{data.quiz_title} · Kelas {data.student_grade}</p></div>
 <div className="mt-6 grid gap-3 sm:grid-cols-4">{[["Status",data.status],["Nilai",`${data.percentage}%`],["Poin",`${data.score}/${data.maximum_score}`],["Waktu",data.time_taken_seconds==null?"-":`${data.time_taken_seconds} detik`]].map(([label,value])=><Card key={label}><p className="text-sm font-bold text-slate-500">{label}</p><p className="mt-2 text-xl font-black">{value}</p></Card>)}</div>
 <div className="mt-6 space-y-4">{data.answers.map(answer=><Card key={answer.question_id}><div className="flex gap-3"><div className={`grid h-10 w-10 shrink-0 place-items-center rounded-full ${answer.is_correct?"bg-emerald-100 text-emerald-600":"bg-red-100 text-red-600"}`}>{answer.is_correct?<CheckCircle2/>:<XCircle/>}</div><div className="min-w-0 flex-1"><div className="flex flex-wrap justify-between gap-2"><h2 className="font-black">Soal {answer.display_order}: {answer.question_text}</h2><b>{answer.marks_awarded}/{answer.marks} poin</b></div>{answer.image_url&&<img src={answer.image_url} alt={answer.image_alt_text||"Gambar soal"} className="mt-4 max-h-72 w-full rounded-xl object-contain"/>}<Answer answer={answer}/>{answer.explanation&&<p className="mt-3 rounded-xl bg-blue-50 p-3 text-sm text-blue-800"><b>Penjelasan:</b> {answer.explanation}</p>}</div></div></Card>)}</div></>;
}
function Back({onClick}){return <Button type="button" variant="secondary" onClick={onClick}><ArrowLeft size={18}/>Kembali</Button>}
function Answer({answer}){if(answer.selected_options?.length)return <div className="mt-4 grid gap-3 sm:grid-cols-2">{answer.selected_options.map((option,index)=><div key={option.option_id} className={`overflow-hidden rounded-xl border-2 ${option.is_correct?"border-emerald-300 bg-emerald-50":"border-red-300 bg-red-50"}`}>{option.image_url&&<img src={option.image_url} alt={option.image_alt_text||option.option_text||`Pilihan ${index+1}`} className="h-44 w-full object-contain p-2"/>}<p className="p-3 font-bold">{option.option_text||option.image_alt_text||`Pilihan ${index+1}`}</p></div>)}</div>;
 if(answer.numeric_answer!=null)return <p className="mt-3"><b>Jawaban:</b> {answer.numeric_answer}</p>;
 if(answer.text_answer)return <p className="mt-3"><b>Jawaban:</b> {answer.text_answer}</p>;
 if(answer.structured_answer!=null)return <pre className="mt-3 overflow-auto rounded-xl bg-slate-50 p-3 text-sm">{JSON.stringify(answer.structured_answer,null,2)}</pre>;
 return <p className="mt-3 text-slate-500">Tidak dijawab.</p>}
