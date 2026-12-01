import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const normalizedError = {
      status: error.response?.status || 0,
      message:
        error.response?.data?.detail ||
        "Tidak dapat terhubung ke server.",
      originalError: error,
    };

    return Promise.reject(normalizedError);
  },
);

export default apiClient;