// Profile picture of whoever is logged in (customer, employee or manager).
// The picture is fetched with the login token, so each person only ever gets their own.
import { reactive } from "vue";
import { getToken } from "@/services/auth";

const API = (process.env.VUE_APP_API_URL || "");
export const MAX_PHOTO_MB = 2;
export const avatar = reactive({ url: "", busy: false, token: "" });

let loading = null;
export function loadAvatar(force = false) {
  const t = getToken();
  if (!t) { setUrl(""); avatar.token = ""; return Promise.resolve(); }
  if (!force && avatar.token === t) return loading || Promise.resolve();
  avatar.token = t;
  loading = (async () => {
    try {
      const res = await fetch(`${API}/api/me/photo?v=${Date.now()}`);
      setUrl(res.status === 200 ? URL.createObjectURL(await res.blob()) : "");
    } catch (e) { setUrl(""); }
    finally { loading = null; }
  })();
  return loading;
}

function setUrl(u) {
  if (avatar.url) URL.revokeObjectURL(avatar.url);
  avatar.url = u;
}

/** Check the file in the browser first (type + size), then upload. Throws Error(message). */
export async function uploadAvatar(file) {
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) throw new Error("Please choose a JPG, PNG or WEBP picture.");
  if (file.size > MAX_PHOTO_MB * 1024 * 1024) throw new Error(`Photo is too big. Please use one under ${MAX_PHOTO_MB} MB.`);
  avatar.busy = true;
  try {
    const fd = new FormData();
    fd.append("photo", file);
    let res;
    try {
      res = await fetch(`${API}/api/me/photo`, { method: "POST", body: fd });
    } catch (e) {
      throw new Error("Can't reach the bank server. Please check the backend is running.");
    }
    const data = await res.json().catch(() => ({}));
    if (res.status === 404 || res.status === 405) {
      // An older backend without the photo feature is still running
      throw new Error("Photo upload isn't available yet. Please restart the backend (python app.py) and try again.");
    }
    if (!res.ok) throw new Error(data.message || "Could not upload the photo.");
    await loadAvatar(true);
  } finally { avatar.busy = false; }
}

export async function removeAvatar() {
  avatar.busy = true;
  try {
    const res = await fetch(`${API}/api/me/photo`, { method: "DELETE" });
    if (!res.ok) throw new Error("Could not remove the photo.");
    setUrl("");
  } finally { avatar.busy = false; }
}
