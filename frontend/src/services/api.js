import axios from "axios";
import { attachAuth } from "./auth";

const api = axios.create({
  baseURL: "http://127.0.0.1:5000", // your Flask backend
});

// Send the login token with every call
attachAuth(api);

export default api;
