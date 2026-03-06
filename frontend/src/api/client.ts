import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1"
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("hia_token");
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export { api };

