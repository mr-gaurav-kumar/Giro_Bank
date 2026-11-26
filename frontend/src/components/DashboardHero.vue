<template>
  <section class="dh-card" :style="{ '--acc': cardStyle.accent }">
    <CardCrest class="dh-crest" />
    <div class="dh-left">
      <span class="dh-date">{{ today }}</span>
      <h2 class="dh-greet">{{ greeting }}, <span>{{ firstName }}</span> <span class="dh-wave">{{ greetEmoji }}</span></h2>
      <p class="dh-sub">Welcome back to GIRO Bank. Here is everything about your money, in one place.</p>
    </div>
    <aside class="dh-quote">
      <Sparkles :size="18" class="dh-quote-ico" />
      <p>“{{ quote.text }}”</p>
      <small>— {{ quote.by }}</small>
    </aside>
  </section>

  <!-- ===== Scan & Pay ===== -->
  <div v-if="showScan" class="dh-modal-bg" @click.self="closeScan">
    <div class="dh-modal">
      <button type="button" class="dh-x" @click="closeScan" aria-label="Close"><X :size="18" /></button>

      <!-- Two slides: pay someone / show my own QR -->
      <div v-if="step === 'scan'" class="dh-slides" :class="{ right: slide === 'receive' }">
        <span class="dh-slides-pill"></span>
        <button type="button" :class="{ on: slide === 'pay' }" @click="setSlide('pay')"><ScanLine :size="16" /> Scan &amp; Pay</button>
        <button type="button" :class="{ on: slide === 'receive' }" @click="setSlide('receive')"><QrCode :size="16" /> My QR</button>
      </div>

      <!-- Slide 2: my QR + UPI ID (receive money) -->
      <div v-if="step === 'scan' && slide === 'receive'" class="dh-receive">
        <UpiQrCard />
      </div>

      <!-- Step 1: find who to pay -->
      <template v-else-if="step === 'scan'">
        <p class="dh-m-sub">Scan a GIRO Bank QR code, upload a QR photo, or type the UPI ID.</p>
        <div class="dh-tabs">
          <button type="button" :class="{ on: mode === 'camera' }" @click="setMode('camera')"><Camera :size="15" /> Camera</button>
          <button type="button" :class="{ on: mode === 'upload' }" @click="setMode('upload')"><ImageIcon :size="15" /> Upload QR</button>
          <button type="button" :class="{ on: mode === 'manual' }" @click="setMode('manual')"><AtSign :size="15" /> UPI ID</button>
        </div>

        <div v-if="mode === 'camera'" class="dh-cam">
          <video ref="video" playsinline muted></video>
          <div class="dh-cam-box"><span></span></div>
          <p v-if="camMsg" class="dh-cam-msg">{{ camMsg }}</p>
        </div>
        <button v-if="mode === 'camera' && !scanning && !busy" type="button" class="dh-btn dh-btn-ghost-dark w-100 dh-again" @click="setMode('camera')">
          <RefreshCw :size="16" /> Scan again
        </button>

        <div v-else-if="mode === 'upload'" class="dh-drop" @click="$refs.file.click()" @dragover.prevent @drop.prevent="onDrop">
          <ImageIcon :size="30" />
          <p><b>Choose a QR code image</b><br /><small>PNG or JPG, like a screenshot of someone's GIRO QR</small></p>
          <input ref="file" type="file" accept="image/*" hidden @change="onFile" />
        </div>

        <form v-else class="dh-manual" @submit.prevent="resolve(manualId)">
          <label>Enter UPI ID</label>
          <input v-model.trim="manualId" placeholder="e.g. neha0616@giro" autocomplete="off" />
          <button type="submit" class="dh-btn dh-btn-navy w-100" :disabled="!manualId || busy">
            <Loader2 v-if="busy" :size="16" class="dh-spin" /> Verify &amp; continue
          </button>
        </form>
        <p v-if="error" class="dh-err">{{ error }}</p>
        <p v-if="lastRead" class="dh-read">QR read: <code>{{ lastRead }}</code></p>
      </template>

      <!-- Step 2: amount -->
      <template v-else-if="step === 'amount'">
        <div class="dh-payee">
          <div class="dh-avatar">{{ initials(payee.name) }}</div>
          <div>
            <p class="dh-payee-label">Paying</p>
            <h5>{{ payee.name }}</h5>
            <small>{{ payee.upi_id }} · {{ payee.bank }} {{ payee.account }}</small>
          </div>
          <span class="dh-verified"><ShieldCheck :size="14" /> Verified</span>
        </div>
        <form @submit.prevent="initiate">
          <div class="dh-amount">
            <span>₹</span>
            <input v-model="amount" type="number" min="1" max="100000" step="0.01" placeholder="0" autofocus />
          </div>
          <div class="dh-chips">
            <button v-for="a in [100, 500, 1000, 2000]" :key="a" type="button" @click="amount = a">₹{{ a.toLocaleString('en-IN') }}</button>
          </div>
          <input v-model.trim="note" class="dh-note" maxlength="60" placeholder="Add a note (optional), e.g. Dinner" />
          <p v-if="error" class="dh-err">{{ error }}</p>
          <div class="dh-row">
            <button type="button" class="dh-btn dh-btn-ghost-dark" @click="backToScan">Back</button>
            <button type="submit" class="dh-btn dh-btn-navy" :disabled="!amount || amount <= 0 || busy">
              <Loader2 v-if="busy" :size="16" class="dh-spin" /> Proceed to pay
            </button>
          </div>
        </form>
      </template>

      <!-- Step 3: OTP + transaction password -->
      <template v-else-if="step === 'confirm'">
        <h4 class="dh-m-title"><Lock :size="20" /> Confirm payment</h4>
        <p class="dh-m-sub">Paying <b>₹{{ money(amount) }}</b> to <b>{{ payee.name }}</b>. We have sent an OTP to your registered email.</p>
        <form class="dh-manual" @submit.prevent="confirm">
          <label>OTP</label>
          <input v-model.trim="otp" inputmode="numeric" maxlength="6" placeholder="6-digit OTP" autocomplete="one-time-code" />
          <label>Transaction password</label>
          <input v-model="txnPassword" type="password" placeholder="Your transaction password" autocomplete="off" />
          <p v-if="error" class="dh-err">{{ error }}</p>
          <button type="submit" class="dh-btn dh-btn-gold w-100" :disabled="otp.length < 6 || !txnPassword || busy">
            <Loader2 v-if="busy" :size="16" class="dh-spin" /> Pay ₹{{ money(amount) }}
          </button>
        </form>
      </template>

      <!-- Step 4: done -->
      <template v-else-if="step === 'done'">
        <div class="dh-success">
          <div class="dh-tick"><CheckCircle2 :size="44" /></div>
          <h4>Payment successful</h4>
          <p class="dh-big">₹{{ money(receipt.amount) }}</p>
          <p>paid to <b>{{ receipt.payee_name }}</b><br /><small>{{ receipt.upi_id }}</small></p>
          <div class="dh-receipt">
            <div><span>UPI Ref</span><b>{{ receipt.reference }}</b></div>
            <div><span>Date</span><b>{{ new Date().toLocaleString('en-IN') }}</b></div>
            <div v-if="note"><span>Note</span><b>{{ note }}</b></div>
            <div><span>Balance now</span><b>₹{{ money(receipt.new_balance) }}</b></div>
          </div>
          <button type="button" class="dh-btn dh-btn-navy w-100" @click="closeScan">Done</button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from "vue";
import axios from "axios";
import {
  ScanLine, Copy, Check, X, Camera, Image as ImageIcon, AtSign,
  Loader2, ShieldCheck, Lock, CheckCircle2, RefreshCw, Sparkles, QrCode,
} from "lucide-vue-next";
import UpiQrCard from "@/components/UpiQrCard.vue";
import CardCrest from "@/components/CardCrest.vue";
import { cardStyle } from "@/composables/useCardStyle";
import { scanVideoFrame, scanImageFile, parseUpi } from "@/utils/qrScan";

const emit = defineEmits(["paid"]);
const API = (process.env.VUE_APP_API_URL || "");
const customerId = Number(localStorage.getItem("customer_id"));
const name = ref(localStorage.getItem("customer_name") || "Customer");

/* ---------- Greeting ---------- */
const hour = new Date().getHours();
const greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
const greetEmoji = hour < 12 ? "☀️" : hour < 17 ? "👋" : "🌙";
const firstName = computed(() => (name.value || "Customer").split(" ")[0]);
const today = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

/* ---------- My UPI + QR ---------- */
const upi = ref({});
const slide = ref("pay");
const copied = ref(false);
/* ---------- A money thought for the day ---------- */
const QUOTES = [
  { text: "Do not save what is left after spending; spend what is left after saving.", by: "Warren Buffett" },
  { text: "A budget is telling your money where to go instead of wondering where it went.", by: "Dave Ramsey" },
  { text: "Beware of little expenses. A small leak will sink a great ship.", by: "Benjamin Franklin" },
  { text: "The habit of saving is itself an education.", by: "T.T. Munger" },
  { text: "Compound interest is the eighth wonder of the world.", by: "Albert Einstein (attributed)" },
  { text: "Wealth consists not in having great possessions, but in having few wants.", by: "Epictetus" },
  { text: "An investment in knowledge pays the best interest.", by: "Benjamin Franklin" },
  { text: "It's not how much money you make, but how much money you keep.", by: "Robert Kiyosaki" },
  { text: "Small daily savings become big yearly wins.", by: "GIRO Bank" },
  { text: "Pay yourself first: move a little to savings the day salary arrives.", by: "GIRO Bank" },
];
const now = new Date();
const quote = QUOTES[(now.getFullYear() * 400 + now.getMonth() * 31 + now.getDate()) % QUOTES.length];
onMounted(async () => {
  try {
    const { data } = await axios.get(`${API}/customer/upi/${customerId}`);
    upi.value = data;
    if (data.name) name.value = data.name;
  } catch (e) { /* account not ready yet */ }
});

const copy = async (text) => {
  try { await navigator.clipboard.writeText(text); } catch (e) {
    const t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select();
    document.execCommand("copy"); t.remove();
  }
  copied.value = true;
  setTimeout(() => { copied.value = false; }, 1800);
};

const openQr = () => { reset(); showScan.value = true; setSlide("receive"); };

/* ---------- Scan & Pay ---------- */
const showScan = ref(false);
const step = ref("scan");
const mode = ref("camera");
const camMsg = ref("");
const video = ref(null);
const manualId = ref("");
const payee = ref({});
const amount = ref("");
const note = ref("");
const otp = ref("");
const txnPassword = ref("");
const sessionId = ref(null);
const receipt = ref({});
const error = ref("");
const busy = ref(false);
const scanning = ref(false);
const lastRead = ref("");
let stream = null;
let timer = null;

const money = (n) => Number(n || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const initials = (n) => (n || "?").split(" ").map((p) => p[0]).join("").slice(0, 2).toUpperCase();
const errMsg = (e, fallback) => e?.response?.data?.message || fallback;

const reset = () => {
  step.value = "scan"; payee.value = {}; amount.value = ""; note.value = ""; otp.value = "";
  txnPassword.value = ""; sessionId.value = null; receipt.value = {}; error.value = ""; manualId.value = ""; lastRead.value = "";
};

const openScan = () => { reset(); showScan.value = true; setSlide("pay"); };
// Switching to "My QR" turns the camera off; coming back to "Scan & Pay" starts it again
const setSlide = (v) => {
  slide.value = v;
  if (v === "receive") stopCamera();
  else setMode("camera");
};
const closeScan = () => { stopCamera(); showScan.value = false; };
const backToScan = () => { reset(); setMode(mode.value === "camera" ? "camera" : mode.value); };

const setMode = async (m) => {
  mode.value = m; error.value = ""; lastRead.value = "";
  stopCamera();
  if (m === "camera") { await nextTick(); startCamera(); }
};

const startCamera = async () => {
  camMsg.value = "Starting camera...";
  if (!navigator.mediaDevices?.getUserMedia) {
    camMsg.value = window.isSecureContext
      ? "Camera is not available in this browser. Use Upload QR or type the UPI ID."
      : "Camera works only on http://localhost or https. Open the app at http://localhost:8080, or use Upload QR / UPI ID.";
    return;
  }
  try {
    // Ask for HD: a sharper picture makes the QR much easier to read on laptop webcams
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
    });
    if (!video.value || !showScan.value) { stopCamera(); return; }
    video.value.srcObject = stream;
    await video.value.play();
    camMsg.value = "Hold the QR code inside the box, about 15-25 cm from the camera";
    scanning.value = true;
    loop();
  } catch (e) {
    camMsg.value = "Couldn't open the camera (permission denied or no camera). Use Upload QR or type the UPI ID.";
  }
};

const stopCamera = () => {
  scanning.value = false;
  if (timer) clearTimeout(timer);
  timer = null;
  if (stream) stream.getTracks().forEach((t) => t.stop());
  stream = null;
};

// Read a frame about 8 times a second until a QR code is found
const loop = async () => {
  const v = video.value;
  if (!stream || !v || !scanning.value) return;
  if (v.readyState >= 2) {
    let text = null;
    try { text = await scanVideoFrame(v); } catch (e) { text = null; }
    if (text && scanning.value) {
      stopCamera();
      if (navigator.vibrate) navigator.vibrate(80);
      camMsg.value = "QR code found";
      handleScanned(text);
      return;
    }
  }
  timer = setTimeout(loop, 120);
};

const decodeImageFile = async (file) => {
  if (!file) return;
  error.value = ""; lastRead.value = ""; busy.value = true;
  try {
    const text = await scanImageFile(file);
    if (text) handleScanned(text);
    else error.value = "No QR code found in this image. Try a clearer or closer picture of the QR.";
  } catch (e) {
    error.value = "This file is not an image.";
  } finally { busy.value = false; }
};
const onFile = (e) => { decodeImageFile(e.target.files[0]); e.target.value = ""; };
const onDrop = (e) => decodeImageFile(e.dataTransfer.files[0]);

// Reads upi://pay?pa=...&am=... (or a plain UPI ID) out of the QR text
const handleScanned = (text) => {
  lastRead.value = "";
  const { vpa, amount: am } = parseUpi(text);
  if (!vpa) {
    lastRead.value = (text || "").slice(0, 80);
    error.value = "This QR code is not a UPI payment QR.";
    return;
  }
  if (!/@giro$/i.test(vpa)) {
    lastRead.value = vpa;
    error.value = "This is another bank's UPI QR. Scan & Pay works between GIRO Bank customers (UPI IDs ending in @giro).";
    return;
  }
  resolve(vpa, am);
};

const resolve = async (vpa, presetAmount = "") => {
  if (!vpa) return;
  busy.value = true; error.value = "";
  try {
    const { data } = await axios.get(`${API}/customer/upi/resolve`, { params: { upi_id: vpa, customer_id: customerId } });
    payee.value = data;
    if (presetAmount) amount.value = presetAmount;
    step.value = "amount";
  } catch (e) {
    error.value = errMsg(e, "Couldn't verify this UPI ID.");
    lastRead.value = vpa;
  } finally { busy.value = false; }
};

const initiate = async () => {
  busy.value = true; error.value = "";
  try {
    const { data } = await axios.post(`${API}/customer/upi/initiate`, {
      customer_id: customerId, upi_id: payee.value.upi_id, amount: Number(amount.value), note: note.value,
    });
    sessionId.value = data.session_id;
    step.value = "confirm";
  } catch (e) { error.value = errMsg(e, "Couldn't start the payment."); } finally { busy.value = false; }
};

const confirm = async () => {
  busy.value = true; error.value = "";
  try {
    const { data } = await axios.post(`${API}/customer/upi/confirm`, {
      customer_id: customerId, session_id: sessionId.value, otp: otp.value, transaction_password: txnPassword.value,
      upi_id: payee.value.upi_id, amount: Number(amount.value), note: note.value,
    });
    receipt.value = data;
    step.value = "done";
    emit("paid", data);
  } catch (e) { error.value = errMsg(e, "Payment failed. Please try again."); } finally { busy.value = false; }
};

defineExpose({ openScan, openQr });
onBeforeUnmount(stopCamera);
</script>

<style scoped>
.dh-card {
  --acc: #c9a227;
  display: flex; justify-content: space-between; align-items: center; gap: 20px; flex-wrap: wrap;
  background:
    repeating-radial-gradient(circle at 100% 100%, transparent 0 14px, color-mix(in srgb, var(--acc) 7%, transparent) 14px 15px),
    linear-gradient(135deg, #ffffff 0%, #f6f9ff 55%, color-mix(in srgb, var(--acc) 9%, #ffffff) 100%);
  border: 1px solid color-mix(in srgb, var(--acc) 22%, #e3eaf6); border-radius: 22px; padding: 28px 30px 26px; margin-bottom: 24px;
  box-shadow: inset 0 1px 0 #fff, inset 0 -1px 0 rgba(11, 31, 58, .04), 0 1px 2px rgba(11, 31, 58, .05), 0 18px 40px rgba(11, 31, 58, .08);
  position: relative; overflow: hidden;
}
.dh-card::before {
  content: ""; position: absolute; left: 0; right: 0; top: 0; height: 4px;
  background: linear-gradient(90deg, var(--acc), color-mix(in srgb, var(--acc) 35%, #fff) 50%, var(--acc));
}
.dh-card::after {
  content: ""; position: absolute; right: -70px; top: -70px; width: 260px; height: 260px; border-radius: 50%;
  background: radial-gradient(circle, color-mix(in srgb, var(--acc) 20%, transparent), transparent 70%); pointer-events: none;
}
.dh-crest { position: absolute; top: 16px; right: 18px; z-index: 2; }
.dh-card .dh-quote { margin-right: 34px; }
.dh-left { min-width: 0; flex: 1 1 360px; position: relative; z-index: 1; }
.dh-date { display: inline-block; font-size: .78rem; font-weight: 700; letter-spacing: .4px; text-transform: uppercase; color: #a8861a; margin-bottom: 6px; }
.dh-greet { margin: 0; font-size: 1.7rem; font-weight: 800; color: #0b1f3a; line-height: 1.2; }
.dh-greet span { color: #1d4ed8; }
.dh-greet .dh-wave { color: inherit; font-size: 1.4rem; }
.dh-sub { margin: 6px 0 14px; color: #64748b; font-size: .93rem; }
.dh-stats { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 4px; }
.dh-stat { display: flex; align-items: center; gap: 10px; background: #fff; border: 1px solid #e3eaf6; border-radius: 14px; padding: 10px 14px; flex: 1 1 160px; max-width: 220px; box-shadow: 0 4px 12px rgba(11, 31, 58, .04); }
.dh-stat small { display: block; font-size: .72rem; color: #64748b; font-weight: 600; }
.dh-stat b { font-size: 1.05rem; color: #0b1f3a; font-weight: 800; }
.dh-stat-ico { width: 32px; height: 32px; border-radius: 10px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.dh-stat-ico.in { background: #dcfce7; color: #15803d; }
.dh-stat-ico.out { background: #fee2e2; color: #b91c1c; }
.dh-stat-ico.tx { background: #e0eaff; color: #1d4ed8; }
.dh-quote { flex: 0 1 300px; position: relative; z-index: 1; background: linear-gradient(135deg, #0b1f3a, #1a3561); color: #fff; border-radius: 18px; padding: 18px 20px; border-bottom: 3px solid #c9a227; box-shadow: 0 14px 28px rgba(11, 31, 58, .22); }
.dh-quote-ico { color: #e6c65c; margin-bottom: 6px; }
.dh-quote p { margin: 0 0 6px; font-size: .92rem; line-height: 1.45; font-style: italic; }
.dh-quote small { color: #e6c65c; font-weight: 700; font-size: .78rem; }
.dh-slides { position: relative; display: grid; grid-template-columns: 1fr 1fr; background: #eef2f8; border-radius: 14px; padding: 4px; margin: 0 44px 16px 0; }
.dh-slides button { position: relative; z-index: 1; border: 0; background: transparent; padding: 10px 6px; font-weight: 800; font-size: .9rem; color: #64748b; display: flex; align-items: center; justify-content: center; gap: 7px; transition: color .2s; }
.dh-slides button.on { color: #fff; }
.dh-slides-pill { position: absolute; top: 4px; bottom: 4px; left: 4px; width: calc(50% - 4px); border-radius: 11px; background: linear-gradient(135deg, #0b1f3a, #1a3561); border-bottom: 2px solid #c9a227; box-shadow: 0 6px 14px rgba(11, 31, 58, .25); transition: transform .3s ease; }
.dh-slides.right .dh-slides-pill { transform: translateX(100%); }
.dh-receive { animation: dh-slide-in .3s ease; padding-top: 4px; }
@keyframes dh-slide-in { from { opacity: 0; transform: translateX(24px); } to { opacity: 1; transform: none; } }
.dh-upi-modal { display: flex; margin-top: 14px; width: 100%; }
.dh-link { border: 0; background: none; color: #a8861a; font-weight: 700; font-size: .78rem; margin-left: auto; padding: 0 4px; }
.dh-link:hover { text-decoration: underline; }
.dh-upi { display: inline-flex; align-items: center; gap: 10px; flex-wrap: wrap; background: #fff; border: 1px dashed #c9d6ee; border-radius: 12px; padding: 7px 8px 7px 14px; }
.dh-upi-label { font-size: .75rem; color: #64748b; font-weight: 600; }
.dh-upi-id { font-weight: 800; color: #0b1f3a; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: .95rem; }
.dh-copy { display: inline-flex; align-items: center; gap: 5px; border: 0; background: #eef3fc; color: #1d4ed8; font-weight: 700; font-size: .78rem; border-radius: 8px; padding: 5px 10px; }
.dh-copy:hover { background: #dfe9fb; }
.dh-actions { display: flex; gap: 12px; flex-wrap: wrap; position: relative; z-index: 1; }

.dh-btn { white-space: nowrap; display: inline-flex; align-items: center; justify-content: center; gap: 8px; border-radius: 14px; padding: 12px 20px; font-weight: 700; font-size: .92rem; border: 1px solid transparent; transition: transform .15s, box-shadow .15s, background .15s; cursor: pointer; }
.dh-btn:disabled { opacity: .55; cursor: not-allowed; }
.dh-btn:hover:not(:disabled) { transform: translateY(-1px); }
.dh-btn-gold { background: linear-gradient(135deg, #0b1f3a, #1a3561); color: #fff; border-bottom: 3px solid #c9a227; box-shadow: 0 12px 24px rgba(11, 31, 58, .25); }
.dh-btn-ghost { background: #fff; color: #0b1f3a; border-color: #d5dfef; box-shadow: 0 6px 16px rgba(11, 31, 58, .06); }
.dh-btn-navy { background: #0b1f3a; color: #fff; }
.dh-btn-navy:hover:not(:disabled) { background: #13294b; }
.dh-btn-ghost-dark { background: #f1f5f9; color: #0b1f3a; }
.dh-row { display: flex; gap: 10px; margin-top: 14px; }
.dh-row .dh-btn { flex: 1; }
.w-100 { width: 100%; }

.dh-modal-bg { position: fixed; inset: 0; background: rgba(8, 20, 40, .55); backdrop-filter: blur(3px); z-index: 2000; display: flex; align-items: center; justify-content: center; padding: 16px; }
.dh-modal { background: #fff; border-radius: 22px; width: 100%; max-width: 440px; max-height: 92vh; overflow-y: auto; padding: 26px; position: relative; box-shadow: 0 30px 70px rgba(0, 0, 0, .3); }
.dh-x { position: absolute; top: 14px; right: 14px; border: 0; background: #f1f5f9; width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #334155; }
.dh-m-title { display: flex; align-items: center; gap: 8px; font-weight: 800; color: #0b1f3a; margin: 0 0 4px; font-size: 1.25rem; }
.dh-m-sub { color: #64748b; font-size: .9rem; margin: 0 0 16px; padding-right: 30px; }

.dh-qr-modal { text-align: center; }
.dh-qr-logo { height: 34px; margin: 4px auto 6px; display: block; }
.dh-qr-hint { color: #64748b; font-size: .88rem; margin: 0 0 14px; }
.dh-qr-frame { display: inline-block; padding: 12px; border-radius: 18px; border: 2px solid #0b1f3a; box-shadow: 0 0 0 6px #f4efe0; background: #fff; }
.dh-qr-frame img { width: 230px; height: 230px; display: block; image-rendering: pixelated; }
.dh-qr-name { margin: 16px 0 2px; font-weight: 800; color: #0b1f3a; }
.dh-qr-id { margin: 0; color: #1d4ed8; font-weight: 700; font-family: ui-monospace, Menlo, Consolas, monospace; }
.dh-qr-acc { margin: 4px 0 0; color: #94a3b8; font-size: .82rem; }

.dh-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; background: #f1f5f9; border-radius: 12px; padding: 4px; margin-bottom: 14px; }
.dh-tabs button { border: 0; background: transparent; border-radius: 9px; padding: 8px 4px; font-weight: 700; font-size: .82rem; color: #475569; display: flex; align-items: center; justify-content: center; gap: 6px; }
.dh-tabs button.on { background: #fff; color: #0b1f3a; box-shadow: 0 2px 8px rgba(0, 0, 0, .08); }
.dh-cam { position: relative; border-radius: 16px; overflow: hidden; background: #0b1f3a; aspect-ratio: 1 / 1; }
.dh-cam video { width: 100%; height: 100%; object-fit: cover; display: block; }
.dh-cam-box { position: absolute; inset: 16%; border: 3px solid rgba(201, 162, 39, .9); border-radius: 18px; box-shadow: 0 0 0 999px rgba(8, 20, 40, .35); overflow: hidden; }
.dh-cam-box span { position: absolute; left: 0; right: 0; height: 2px; background: #c9a227; box-shadow: 0 0 12px #c9a227; animation: dh-scan 2s linear infinite; }
@keyframes dh-scan { 0% { top: 4%; } 50% { top: 94%; } 100% { top: 4%; } }
.dh-cam-msg { position: absolute; left: 10px; right: 10px; bottom: 10px; margin: 0; background: rgba(8, 20, 40, .75); color: #fff; font-size: .8rem; border-radius: 10px; padding: 8px 10px; text-align: center; }
.dh-drop { border: 2px dashed #c9d6ee; border-radius: 16px; padding: 34px 18px; text-align: center; color: #1d4ed8; background: #f8fbff; cursor: pointer; }
.dh-drop:hover { background: #eef4ff; }
.dh-drop p { margin: 10px 0 0; color: #334155; }
.dh-drop small { color: #64748b; }
.dh-manual { display: flex; flex-direction: column; gap: 8px; }
.dh-manual label { font-size: .8rem; font-weight: 700; color: #334155; }
.dh-manual input, .dh-note { border: 1px solid #d5dfef; border-radius: 12px; padding: 11px 14px; font-size: .95rem; outline: none; width: 100%; }
.dh-manual input:focus, .dh-note:focus { border-color: #1d4ed8; box-shadow: 0 0 0 3px rgba(29, 78, 216, .12); }
.dh-manual .dh-btn { margin-top: 6px; }
.dh-again { margin-top: 10px; }
.dh-read { margin: 8px 0 0; font-size: .8rem; color: #64748b; word-break: break-all; }
.dh-read code { color: #0b1f3a; background: #f1f5f9; padding: 2px 6px; border-radius: 6px; }
.dh-err { margin: 10px 0 0; color: #b91c1c; background: #fef2f2; border: 1px solid #fecaca; border-radius: 10px; padding: 8px 12px; font-size: .85rem; }

.dh-payee { display: flex; align-items: center; gap: 12px; background: #f8fbff; border: 1px solid #e3eaf6; border-radius: 16px; padding: 14px; margin: 18px 0 16px; }
.dh-payee h5 { margin: 0; font-weight: 800; color: #0b1f3a; font-size: 1.05rem; }
.dh-payee small { color: #64748b; }
.dh-payee-label { margin: 0; font-size: .72rem; text-transform: uppercase; letter-spacing: .5px; color: #94a3b8; font-weight: 700; }
.dh-avatar { width: 46px; height: 46px; border-radius: 50%; background: linear-gradient(135deg, #0b1f3a, #1d4ed8); color: #fff; font-weight: 800; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.dh-verified { margin-left: auto; display: inline-flex; align-items: center; gap: 4px; font-size: .72rem; font-weight: 700; color: #15803d; background: #dcfce7; border-radius: 20px; padding: 4px 8px; }
.dh-amount { display: flex; align-items: center; justify-content: center; gap: 4px; border-bottom: 2px solid #e2e8f0; padding: 6px 0 8px; }
.dh-amount span { font-size: 2rem; font-weight: 800; color: #0b1f3a; }
.dh-amount input { border: 0; outline: none; font-size: 2.4rem; font-weight: 800; color: #0b1f3a; width: 220px; text-align: center; background: transparent; }
.dh-amount input::-webkit-outer-spin-button, .dh-amount input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.dh-amount input[type=number] { -moz-appearance: textfield; appearance: textfield; }
.dh-chips { display: flex; justify-content: center; gap: 8px; margin: 12px 0; flex-wrap: wrap; }
.dh-chips button { border: 1px solid #d5dfef; background: #fff; border-radius: 20px; padding: 5px 12px; font-weight: 700; font-size: .82rem; color: #0b1f3a; }
.dh-chips button:hover { background: #eef3fc; }

.dh-success { text-align: center; padding-top: 6px; }
.dh-tick { width: 78px; height: 78px; margin: 0 auto 10px; border-radius: 50%; background: #dcfce7; color: #16a34a; display: flex; align-items: center; justify-content: center; animation: dh-pop .4s ease-out; }
@keyframes dh-pop { 0% { transform: scale(.4); opacity: 0; } 100% { transform: scale(1); opacity: 1; } }
.dh-success h4 { font-weight: 800; color: #0b1f3a; margin: 0; }
.dh-big { font-size: 2.2rem; font-weight: 800; color: #0b1f3a; margin: 4px 0; }
.dh-success p { color: #475569; }
.dh-receipt { background: #f8fafc; border-radius: 14px; padding: 12px 16px; margin: 12px 0 16px; text-align: left; }
.dh-receipt div { display: flex; justify-content: space-between; gap: 10px; padding: 5px 0; font-size: .86rem; border-bottom: 1px dashed #e2e8f0; }
.dh-receipt div:last-child { border-bottom: 0; }
.dh-receipt span { color: #64748b; }
.dh-receipt b { color: #0b1f3a; text-align: right; word-break: break-all; }
.dh-spin { animation: dh-rot 1s linear infinite; }
@keyframes dh-rot { to { transform: rotate(360deg); } }

@media (max-width: 576px) {
  .dh-card { padding: 20px; }
  .dh-greet { font-size: 1.35rem; }
  .dh-actions { width: 100%; }
  .dh-actions .dh-btn { flex: 1; }
  .dh-stat { max-width: none; }
}

/* Dark mode */
:global([data-theme="dark"]) .dh-card { background: linear-gradient(135deg, #1e293b, #172338); border-color: rgba(255, 255, 255, .08); }
:global([data-theme="dark"]) .dh-greet { color: #fff; }
:global([data-theme="dark"]) .dh-greet span:not(.dh-wave) { color: #93c5fd; }
:global([data-theme="dark"]) .dh-sub { color: #94a3b8; }
:global([data-theme="dark"]) .dh-upi { background: #0f172a; border-color: #334155; }
:global([data-theme="dark"]) .dh-upi-id { color: #fff; }
:global([data-theme="dark"]) .dh-stat { background: #0f172a; border-color: #334155; }
:global([data-theme="dark"]) .dh-stat b { color: #fff; }
:global([data-theme="dark"]) .dh-btn-ghost { background: #0f172a; color: #fff; border-color: #334155; }
</style>
