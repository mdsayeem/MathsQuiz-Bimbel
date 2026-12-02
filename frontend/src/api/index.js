import api from "./client";


export const auth = {
  login: async (body) => {
    const response = await api.post(
      "/api/auth/login",
      body,
    );

    return response.data;
  },

  me: async () => {
    const response = await api.get(
      "/api/auth/me",
    );

    return response.data;
  },
};


export const admin = {
  quizzes: async (params = {}) => {
    const response = await api.get(
      "/api/admin/quizzes",
      {
        params,
      },
    );

    return response.data;
  },

  quiz: async (quizId) => {
    const response = await api.get(
      `/api/admin/quizzes/${quizId}`,
    );

    return response.data;
  },

  createQuiz: async (body) => {
    const response = await api.post(
      "/api/admin/quizzes",
      body,
    );

    return response.data;
  },

  updateQuiz: async (
    quizId,
    body,
  ) => {
    const response = await api.patch(
      `/api/admin/quizzes/${quizId}`,
      body,
    );

    return response.data;
  },

  deleteQuiz: async (quizId) => {
    const response = await api.delete(
      `/api/admin/quizzes/${quizId}`,
    );

    return response.data;
  },

  questions: async (quizId) => {
    const response = await api.get(
      `/api/admin/quizzes/${quizId}/questions`,
    );

    return response.data;
  },

  addQuestion: async (
    quizId,
    body,
  ) => {
    const response = await api.post(
      `/api/admin/quizzes/${quizId}/questions`,
      body,
    );

    return response.data;
  },

  updateQuestion: async (
    questionId,
    body,
  ) => {
    const response = await api.patch(
      `/api/admin/questions/${questionId}`,
      body,
    );

    return response.data;
  },

  deleteQuestion: async (
    questionId,
  ) => {
    const response = await api.delete(
      `/api/admin/questions/${questionId}`,
    );

    return response.data;
  },

  publish: async (quizId) => {
    const response = await api.post(
      `/api/admin/quizzes/${quizId}/publish`,
    );

    return response.data;
  },

  close: async (quizId) => {
    const response = await api.post(
      `/api/admin/quizzes/${quizId}/close`,
    );

    return response.data;
  },

  results: async (quizId) => {
    const response = await api.get(
      `/api/admin/quizzes/${quizId}/results`,
    );

    return response.data;
  },

  attempt: async (attemptId) => {
    const response = await api.get(
      `/api/admin/attempts/${attemptId}`,
    );

    return response.data;
  },

  uploadQuestionImage: async (
    imageFile,
  ) => {
    const formData = new FormData();

    formData.append(
      "image",
      imageFile,
    );

    /*
     * Do not set Content-Type manually.
     * Axios adds the correct multipart boundary.
     */
    const response = await api.post(
      "/api/admin/media/question-image",
      formData,
    );

    return response.data;
  },
};


export const student = {
  find: async (quizCode) => {
    const normalizedCode = quizCode
      .trim()
      .toUpperCase();

    const response = await api.get(
      `/api/public/quizzes/code/${encodeURIComponent(
        normalizedCode,
      )}`,
    );

    return response.data;
  },

  start: async (
    quizId,
    body,
  ) => {
    const response = await api.post(
      `/api/public/quizzes/${quizId}/attempts`,
      body,
    );

    return response.data;
  },

  load: async (
    attemptId,
    attemptToken,
  ) => {
    const response = await api.get(
      `/api/public/attempts/${attemptId}`,
      {
        headers: {
          "X-Attempt-Token":
            attemptToken,
        },
      },
    );

    return response.data;
  },

  save: async (
    attemptId,
    questionId,
    attemptToken,
    body,
  ) => {
    const response = await api.put(
      `/api/public/attempts/${attemptId}/answers/${questionId}`,
      body,
      {
        headers: {
          "X-Attempt-Token":
            attemptToken,
        },
      },
    );

    return response.data;
  },

  submit: async (
    attemptId,
    attemptToken,
  ) => {
    const response = await api.post(
      `/api/public/attempts/${attemptId}/submit`,
      {},
      {
        headers: {
          "X-Attempt-Token":
            attemptToken,
        },
      },
    );

    return response.data;
  },

  result: async (
    attemptId,
    attemptToken,
  ) => {
    const response = await api.get(
      `/api/public/attempts/${attemptId}/result`,
      {
        headers: {
          "X-Attempt-Token":
            attemptToken,
        },
      },
    );

    return response.data;
  },
};