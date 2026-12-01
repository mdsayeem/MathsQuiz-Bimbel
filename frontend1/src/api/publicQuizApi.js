import apiClient from "./client";

export async function findQuizByCode(quizCode) {
  const normalizedCode = quizCode
    .trim()
    .toUpperCase();

  const response = await apiClient.get(
    `/api/public/quizzes/code/${encodeURIComponent(
      normalizedCode,
    )}`,
  );

  return response.data;
}