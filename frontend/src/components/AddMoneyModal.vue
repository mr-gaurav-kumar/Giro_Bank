<template>
  <div v-if="open" class="am-bg" @click.self="close">
    <div class="am-modal">
      <button type="button" class="am-x" @click="close" aria-label="Close"><X :size="18" /></button>
      <h4 class="am-title"><PlusCircle :size="20" /> Add Money</h4>
      <p class="am-sub">Send a request to add money to your account. A bank Cashier or the Manager will check it and approve it, then the amount is added to your balance.</p>

      <div v-if="sent" class="am-sent">
        <div class="am-tick"><Hourglass :size="30" /></div>
        <h5>Request sent for approval</h5>
        <p>₹{{ money(sent.amount) }} · {{ sent.mode }}<br /><small>Request #{{ sent.id }} · {{ sent.created_at }}</small></p>
        <p class="am-note">You will get a notification and an email as soon as the bank approves it.</p>
        <button type="button" class="am-btn am-light" @click="sent = null">Add another</button>
      </div>

      <form v-else class="am-form" @submit.prevent="submit">
        <label>Amount</label>
        <div class="am-amount">
          <span>₹</span>
          <input v-model="amount" type="number" min="1" :max="limit" step="0.01" placeholder="0" />
        </div>
        <div class="am-chips">
          <button v-for="a in [1000, 5000, 10000, 25000]" :key="a" type="button" @click="amount = a">₹{{ a.toLocaleString('en-IN') }}</button>
        </div>

        <label>How are you adding it?</label>
        <div class="am-modes">
          <button v-for="m in modes" :key="m" type="button" :class="{ on: mode === m }" @click="mode = m">
            <component :is="modeIcon(m)" :size="16" /> {{ m }}
          </button>
        </div>

        <label>Reference <small>(slip no., cheque no. or UTR, optional)</small></label>
        <input v-model.trim="reference" class="am-input" maxlength="100" placeholder="e.g. CHQ 000231 or UTR 4521..." />
        <label>Note <small>(optional)</small></label>
        <input v-model.trim="note" class="am-input" maxlength="300" placeholder="e.g. Salary cash deposit" />

        <p v-if="error" class="am-err">{{ error }}</p>
        <button type="submit" class="am-btn am-navy" :disabled="!amount || amount <= 0 || busy">
          <Loader2 v-if="busy" :size="16" class="am-spin" /> Send for approval
        </button>
      </form>

      <div v-if="requests.length" class="am-list">
        <h6>Your recent requests</h6>
        <div v-for="r in requests" :key="r.id" class="am-row">
          <div class="am-row-main">
            <b>₹{{ money(r.amount) }}</b>
            <small>{{ r.mode }}<template v-if="r.reference"> · {{ r.reference }}</template></small>
            <small class="am-time">#{{ r.id }} · {{ r.created_at }}</small>
            <small v-if="r.status === 'Rejected' && r.reason" class="am-reason">Reason: {{ r.reason }}</small>
            <small v-if="r.decided_by" class="am-time">By {{ r.decided_by }}</small>
          </div>
          <div class="am-row-side">
            <span class="am-chip" :class="r.status.toLowerCase()">{{ r.status }}</span>
            <button v-if="r.status === 'Pending'" type="button" class="am-cancel" @click="cancel(r)">Cancel</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import axios from "axios";
import { X, PlusCircle, Hourglass, Loader2, Banknote, FileCheck, Landmark, ScrollText } from "lucide-vue-next";

const API = (process.env.VUE_APP_API_URL || "");
const customerId = Number(localStorage.getItem("customer_id"));
const open = ref(false);
const modes = ref(["Cash deposit at branch", "Cheque deposit", "Transfer from another bank (NEFT/IMPS/RTGS)", "Demand draft"]);
const limit = ref(200000);
const amount = ref("");
const mode = ref(modes.value[0]);
const reference = ref("");
const note = ref("");
const error = ref("");
const busy = ref(false);
const sent = ref(null);
const requests = ref([]);

const money = (n) => Number(n || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const modeIcon = (m) => (m.startsWith("Cash") ? Banknote : m.startsWith("Cheque") ? FileCheck : m.startsWith("Transfer") ? Landmark : ScrollText);

const load = async () => {
  try {
    const { data } = await axios.get(`${API}/customer/fund-requests/${customerId}`);
    requests.value = data.requests || [];
    if (data.modes) modes.value = data.modes;
    if (data.limit) limit.value = data.limit;
  } catch (e) { /* keep defaults */ }
};

const show = () => {
  open.value = true; sent.value = null; error.value = "";
  amount.value = ""; reference.value = ""; note.value = ""; mode.value = modes.value[0];
  load();
};
const close = () => { open.value = false; };

const submit = async () => {
  busy.value = true; error.value = "";
  try {
    const { data } = await axios.post(`${API}/customer/fund-requests`, {
      customer_id: customerId, amount: Number(amount.value), mode: mode.value, reference: reference.value, note: note.value,
    });
    sent.value = data.request;
    load();
  } catch (e) {
    error.value = e?.response?.data?.message || "Couldn't send the request. Please try again.";
  } finally { busy.value = false; }
};

const cancel = async (r) => {
  try {
    await axios.post(`${API}/customer/fund-requests/${r.id}/cancel`, { customer_id: customerId });
    load();
  } catch (e) { error.value = e?.response?.data?.message || "Couldn't cancel"; }
};

defineExpose({ show });
</script>

<style scoped>
.am-bg { position: fixed; inset: 0; background: rgba(8, 20, 40, .55); backdrop-filter: blur(3px); z-index: 2000; display: flex; align-items: center; justify-content: center; padding: 16px; }
.am-modal { background: #fff; border-radius: 22px; width: 100%; max-width: 480px; max-height: 92vh; overflow-y: auto; padding: 26px; position: relative; box-shadow: 0 30px 70px rgba(0, 0, 0, .3); }
.am-x { position: absolute; top: 14px; right: 14px; border: 0; background: #f1f5f9; width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #334155; }
.am-title { display: flex; align-items: center; gap: 8px; font-weight: 800; color: #0b1f3a; margin: 0 0 4px; font-size: 1.25rem; }
.am-sub { color: #64748b; font-size: .86rem; margin: 0 0 16px; padding-right: 26px; }
.am-form { display: flex; flex-direction: column; gap: 8px; }
.am-form label { font-size: .8rem; font-weight: 700; color: #334155; margin-top: 4px; }
.am-form label small { font-weight: 500; color: #94a3b8; }
.am-amount { display: flex; align-items: center; justify-content: center; gap: 4px; border-bottom: 2px solid #e2e8f0; padding: 2px 0 6px; }
.am-amount span { font-size: 1.8rem; font-weight: 800; color: #0b1f3a; }
.am-amount input { border: 0; outline: none; font-size: 2.2rem; font-weight: 800; color: #0b1f3a; width: 230px; text-align: center; background: transparent; }
.am-amount input::-webkit-outer-spin-button, .am-amount input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.am-amount input[type=number] { -moz-appearance: textfield; appearance: textfield; }
.am-chips { display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin: 4px 0; }
.am-chips button { border: 1px solid #d5dfef; background: #fff; border-radius: 20px; padding: 5px 12px; font-weight: 700; font-size: .82rem; color: #0b1f3a; }
.am-chips button:hover { background: #eef3fc; }
.am-modes { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.am-modes button { border: 1px solid #d5dfef; background: #fff; border-radius: 12px; padding: 9px 10px; font-size: .8rem; font-weight: 700; color: #334155; display: flex; align-items: center; gap: 7px; text-align: left; line-height: 1.25; }
.am-modes button.on { border-color: #0b1f3a; background: #0b1f3a; color: #fff; box-shadow: inset 0 -2px 0 #c9a227; }
.am-input { border: 1px solid #d5dfef; border-radius: 12px; padding: 10px 14px; font-size: .92rem; outline: none; width: 100%; }
.am-input:focus { border-color: #1d4ed8; box-shadow: 0 0 0 3px rgba(29, 78, 216, .12); }
.am-btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; border-radius: 14px; padding: 12px 18px; font-weight: 700; font-size: .92rem; border: 0; width: 100%; margin-top: 8px; }
.am-btn:disabled { opacity: .55; }
.am-navy { background: linear-gradient(135deg, #0b1f3a, #1a3561); color: #fff; border-bottom: 3px solid #c9a227; }
.am-light { background: #f1f5f9; color: #0b1f3a; }
.am-err { margin: 6px 0 0; color: #b91c1c; background: #fef2f2; border: 1px solid #fecaca; border-radius: 10px; padding: 8px 12px; font-size: .85rem; }
.am-sent { text-align: center; padding: 6px 0 4px; }
.am-tick { width: 70px; height: 70px; margin: 0 auto 10px; border-radius: 50%; background: #fef3c7; color: #b45309; display: flex; align-items: center; justify-content: center; }
.am-sent h5 { font-weight: 800; color: #0b1f3a; margin: 0 0 6px; }
.am-sent p { color: #475569; margin: 0 0 6px; }
.am-note { font-size: .84rem; }
.am-list { margin-top: 20px; border-top: 1px dashed #e2e8f0; padding-top: 14px; }
.am-list h6 { font-weight: 800; color: #0b1f3a; font-size: .9rem; margin-bottom: 8px; }
.am-row { display: flex; justify-content: space-between; gap: 10px; padding: 10px 12px; border: 1px solid #eef2f7; border-radius: 12px; margin-bottom: 8px; }
.am-row-main { display: flex; flex-direction: column; min-width: 0; }
.am-row-main b { color: #0b1f3a; }
.am-row-main small { color: #64748b; font-size: .78rem; }
.am-time { color: #94a3b8 !important; }
.am-reason { color: #b91c1c !important; }
.am-row-side { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }
.am-chip { font-size: .72rem; font-weight: 800; border-radius: 20px; padding: 3px 10px; white-space: nowrap; }
.am-chip.pending { background: #fef3c7; color: #b45309; }
.am-chip.approved { background: #dcfce7; color: #15803d; }
.am-chip.rejected { background: #fee2e2; color: #b91c1c; }
.am-chip.cancelled { background: #f1f5f9; color: #64748b; }
.am-cancel { border: 0; background: none; color: #64748b; font-size: .75rem; font-weight: 700; text-decoration: underline; padding: 0; }
.am-spin { animation: am-rot 1s linear infinite; }
@keyframes am-rot { to { transform: rotate(360deg); } }
</style>
