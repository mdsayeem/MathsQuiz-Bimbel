import api from "./client";

export const auth = {
  login: async (body) => (await api.post("/api/auth/login", body)).data,
  me: async () => (await api.get("/api/auth/me")).data,
};

export const admin = {
  quizzes: async (params = {}) => (await api.get("/api/admin/quizzes", { params })).data,
  quiz: async (quizId) => (await api.get(`/api/admin/quizzes/${quizId}`)).data,
  createQuiz: async (body) => (await api.post("/api/admin/quizzes", body)).data,
  updateQuiz: async (quizId, body) => (await api.patch(`/api/admin/quizzes/${quizId}`, body)).data,
  deleteQuiz: async (quizId) => (await api.delete(`/api/admin/quizzes/${quizId}`)).data,
  questions: async (quizId) => (await api.get(`/api/admin/quizzes/${quizId}/questions`)).data,
  question: async (questionId) => (await api.get(`/api/admin/questions/${questionId}`)).data,
  addQuestion: async (quizId, body) => (await api.post(`/api/admin/quizzes/${quizId}/questions`, body)).data,
  updateQuestion: async (questionId, body) => (await api.patch(`/api/admin/questions/${questionId}`, body)).data,
  deleteQuestion: async (questionId) => (await api.delete(`/api/admin/questions/${questionId}`)).data,
  publish: async (quizId) => (await api.post(`/api/admin/quizzes/${quizId}/publish`)).data,
  close: async (quizId) => (await api.post(`/api/admin/quizzes/${quizId}/close`)).data,
  results: async (quizId) => (await api.get(`/api/admin/quizzes/${quizId}/results`)).data,
  attempt: async (attemptId) => (await api.get(`/api/admin/attempts/${attemptId}`)).data,
  uploadQuestionImage: async (imageFile) => {
    const formData = new FormData();
    formData.append("image", imageFile);
    return (await api.post("/api/admin/media/question-image", formData)).data;
  },
};

const attemptHeaders = (attemptToken) => ({ headers: { "X-Attempt-Token": attemptToken } });

export const student = {
  find: async (quizCode) => (await api.get(`/api/public/quizzes/code/${encodeURIComponent(quizCode.trim().toUpperCase())}`)).data,
  start: async (quizId, body) => (await api.post(`/api/public/quizzes/${quizId}/attempts`, body)).data,
  load: async (attemptId, token) => (await api.get(`/api/public/attempts/${attemptId}`, attemptHeaders(token))).data,
  save: async (attemptId, questionId, token, body) => (await api.put(`/api/public/attempts/${attemptId}/answers/${questionId}`, body, attemptHeaders(token))).data,
  nextQuestion: async (attemptId, token) => (await api.post(`/api/public/attempts/${attemptId}/next-question`, {}, attemptHeaders(token))).data,
  submit: async (attemptId, token) => (await api.post(`/api/public/attempts/${attemptId}/submit`, {}, attemptHeaders(token))).data,
  result: async (attemptId, token) => (await api.get(`/api/public/attempts/${attemptId}/result`, attemptHeaders(token))).data,
};
