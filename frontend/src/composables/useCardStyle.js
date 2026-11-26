// Accent colour + dot count for the customer's own top cards (dashboard and profile).
// The bank decides these; the customer only ever gets a colour and a number, no names.
import { reactive } from "vue";
import axios from "axios";

const DEFAULT_ACCENT = "#c9a227";
export const cardStyle = reactive({ accent: DEFAULT_ACCENT, dots: 1, ready: false, forId: null });

export async function loadCardStyle(force = false) {
  const id = Number(localStorage.getItem("customer_id"));
  if (!id) return cardStyle;
  if (cardStyle.ready && cardStyle.forId === id && !force) return cardStyle;
  try {
    const { data } = await axios.get(`${process.env.VUE_APP_API_URL || ""}/customer/card-style/${id}`);
    cardStyle.accent = /^#[0-9a-f]{6}$/i.test(data.accent || "") ? data.accent : DEFAULT_ACCENT;
    cardStyle.dots = Math.min(3, Math.max(1, Number(data.dots) || 1));
    cardStyle.ready = true;
    cardStyle.forId = id;
  } catch (e) { /* keep the default look */ }
  return cardStyle;
}
