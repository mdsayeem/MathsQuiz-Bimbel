import axios from "axios";
const api=axios.create({baseURL:import.meta.env.VITE_API_BASE_URL||"http://127.0.0.1:8000",timeout:20000});
api.interceptors.request.use(c=>{const t=localStorage.getItem("adminToken");if(t)c.headers.Authorization=`Bearer ${t}`;return c});
api.interceptors.response.use(r=>r,e=>Promise.reject({status:e.response?.status||0,message:e.response?.data?.detail||"Tidak dapat terhubung ke server.",data:e.response?.data,original:e}));
export default api;
