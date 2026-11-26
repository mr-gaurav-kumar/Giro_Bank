<template>
  <div class="uq">
    <template v-if="upi.upi_id">
      <p class="uq-hint">Scan this code in GIRO Bank to pay {{ compact ? 'you' : 'me' }}</p>
      <div class="uq-frame"><img :src="qrImage" alt="UPI QR code" /></div>
      <h4 class="uq-name">{{ upi.name }}</h4>
      <p class="uq-id">{{ upi.upi_id }}</p>
      <p class="uq-acc">GIRO Bank · A/c {{ upi.account }}</p>
      <div class="uq-row">
        <button type="button" class="uq-btn uq-light" @click="copy">
          <component :is="copied ? Check : Copy" :size="16" /> {{ copied ? 'Copied' : 'Copy UPI ID' }}
        </button>
        <button type="button" class="uq-btn uq-navy" @click="download"><Download :size="16" /> Download QR</button>
      </div>
    </template>
    <p v-else-if="failed" class="uq-hint">Your UPI ID will appear once your account is active.</p>
    <p v-else class="uq-hint">Loading your QR...</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import axios from "axios";
import { Copy, Check, Download } from "lucide-vue-next";
import qrcode from "@/vendor/qrcode";

defineProps({ compact: { type: Boolean, default: false } });
const emit = defineEmits(["loaded"]);
const customerId = Number(localStorage.getItem("customer_id"));
const upi = ref({});
const failed = ref(false);
const copied = ref(false);

// Error level "L" keeps the QR less dense (bigger squares), so laptop webcams read it easily
const qrImage = computed(() => {
  if (!upi.value.qr_payload) return "";
  const q = qrcode(0, "L");
  q.addData(upi.value.qr_payload);
  q.make();
  return q.createDataURL(10, 20);
});

onMounted(async () => {
  try {
    const { data } = await axios.get(`${process.env.VUE_APP_API_URL || ""}/customer/upi/${customerId}`);
    upi.value = data;
    emit("loaded", data);
  } catch (e) { failed.value = true; }
});

const copy = async () => {
  const text = upi.value.upi_id;
  try { await navigator.clipboard.writeText(text); } catch (e) {
    const t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select();
    document.execCommand("copy"); t.remove();
  }
  copied.value = true;
  setTimeout(() => { copied.value = false; }, 1800);
};

// A shareable card: QR in the middle, name and UPI ID under it
const download = () => {
  const img = new Image();
  img.onload = () => {
    const W = 600, H = 820, c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    g.imageSmoothingEnabled = false;
    g.fillStyle = "#ffffff"; g.fillRect(0, 0, W, H);
    g.fillStyle = "#0b1f3a"; g.fillRect(0, 0, W, 110);
    g.fillStyle = "#c9a227"; g.fillRect(0, 110, W, 5);
    g.fillStyle = "#ffffff"; g.font = "bold 40px Arial"; g.textAlign = "center";
    g.fillText("GIRO Bank", W / 2, 70);
    g.fillStyle = "#475569"; g.font = "22px Arial";
    g.fillText("Scan in GIRO Bank to pay", W / 2, 165);
    g.drawImage(img, 90, 195, 420, 420);
    g.fillStyle = "#0b1f3a"; g.font = "bold 32px Arial";
    g.fillText(upi.value.name || "", W / 2, 670);
    g.fillStyle = "#1d4ed8"; g.font = "26px Arial";
    g.fillText(upi.value.upi_id || "", W / 2, 712);
    g.fillStyle = "#94a3b8"; g.font = "18px Arial";
    g.fillText("GIRO Bank · A/c " + (upi.value.account || ""), W / 2, 760);
    const a = document.createElement("a");
    a.href = c.toDataURL("image/png");
    a.download = `GIRO_UPI_QR_${(upi.value.upi_id || "me").replace("@", "_")}.png`;
    a.click();
  };
  img.src = qrImage.value;
};
</script>

<style scoped>
.uq { text-align: center; }
.uq-hint { color: #64748b; font-size: .88rem; margin: 0 0 14px; }
.uq-frame { display: inline-block; padding: 12px; border-radius: 18px; border: 2px solid #0b1f3a; box-shadow: 0 0 0 6px #f4efe0; background: #fff; }
.uq-frame img { width: 240px; height: 240px; display: block; image-rendering: pixelated; }
.uq-name { margin: 16px 0 2px; font-weight: 800; color: #0b1f3a; font-size: 1.3rem; }
.uq-id { margin: 0; color: #1d4ed8; font-weight: 700; font-family: ui-monospace, Menlo, Consolas, monospace; }
.uq-acc { margin: 4px 0 0; color: #94a3b8; font-size: .82rem; }
.uq-row { display: flex; gap: 10px; margin-top: 16px; }
.uq-btn { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 8px; border-radius: 14px; padding: 11px 14px; font-weight: 700; font-size: .9rem; border: 0; white-space: nowrap; }
.uq-light { background: #f1f5f9; color: #0b1f3a; }
.uq-navy { background: #0b1f3a; color: #fff; }
.uq-navy:hover { background: #13294b; }
:global([data-theme="dark"]) .uq-name { color: #fff; }
:global([data-theme="dark"]) .uq-light { background: #334155; color: #fff; }
</style>
