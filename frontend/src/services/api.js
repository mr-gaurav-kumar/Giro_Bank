import axios from "axios";
import { attachAuth } from "./auth";

const api = axios.create({
  baseURL: (process.env.VUE_APP_API_URL || ""), // your Flask backend
});

// Send the login token with every call
attachAuth(api);

export default api;
