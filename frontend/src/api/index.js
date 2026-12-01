import api from "./client";
export const auth={login:async b=>(await api.post("/api/auth/login",b)).data,me:async()=>(await api.get("/api/auth/me")).data};
export const admin={
 quizzes:async(params={})=>(await api.get("/api/admin/quizzes",{params})).data,
 quiz:async id=>(await api.get(`/api/admin/quizzes/${id}`)).data,
 createQuiz:async b=>(await api.post("/api/admin/quizzes",b)).data,
 updateQuiz:async(id,b)=>(await api.patch(`/api/admin/quizzes/${id}`,b)).data,
 deleteQuiz:async id=>(await api.delete(`/api/admin/quizzes/${id}`)).data,
 questions:async id=>(await api.get(`/api/admin/quizzes/${id}/questions`)).data,
 addQuestion:async(id,b)=>(await api.post(`/api/admin/quizzes/${id}/questions`,b)).data,
 updateQuestion:async(id,b)=>(await api.patch(`/api/admin/questions/${id}`,b)).data,
 deleteQuestion:async id=>(await api.delete(`/api/admin/questions/${id}`)).data,
 publish:async id=>(await api.post(`/api/admin/quizzes/${id}/publish`)).data,
 close:async id=>(await api.post(`/api/admin/quizzes/${id}/close`)).data,
 results:async id=>(await api.get(`/api/admin/quizzes/${id}/results`)).data,
 attempt:async id=>(await api.get(`/api/admin/attempts/${id}`)).data
};
export const student={
 find:async c=>(await api.get(`/api/public/quizzes/code/${encodeURIComponent(c.trim().toUpperCase())}`)).data,
 start:async(id,b)=>(await api.post(`/api/public/quizzes/${id}/attempts`,b)).data,
 load:async(id,t)=>(await api.get(`/api/public/attempts/${id}`,{headers:{"X-Attempt-Token":t}})).data,
 save:async(a,q,t,b)=>(await api.put(`/api/public/attempts/${a}/answers/${q}`,b,{headers:{"X-Attempt-Token":t}})).data,
 submit:async(id,t)=>(await api.post(`/api/public/attempts/${id}/submit`,{},{headers:{"X-Attempt-Token":t}})).data,
 result:async(id,t)=>(await api.get(`/api/public/attempts/${id}/result`,{headers:{"X-Attempt-Token":t}})).data
};
