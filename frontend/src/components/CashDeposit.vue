<template>
  <div class="sd-page">
    <div class="sd-pagehead">
      <div>
        <h1>Cash Deposit</h1>
        <p>Customer branch par cash de raha hai? Account dhoondo, amount daalo aur deposit karo. Paisa turant account mein credit hota hai, customer ko email jaata hai, aur transaction mein aapka naam record hota hai.</p>
      </div>
      <button type="button" class="sd-btn sd-btn-soft" @click="loadHistory"><RefreshCw :size="15" /> Refresh</button>
    </div>

    <div v-if="denied" class="sd-error" style="margin-top: 8px;">
      <ShieldAlert :size="18" />
      <span>{{ denied }} Ask the Branch Manager to set your role to <b>Cashier / Teller</b> on the Employees page.</span>
    </div>

    <template v-else>
      <div class="sd-mini-kpis">
        <div class="sd-mini tone-green">
          <span class="sd-kpi-icon"><Banknote :size="17" /></span>
          <div><b>{{ inr(today.total) }}</b><span>Cash deposited today</span></div>
        </div>
        <div class="sd-mini tone-violet">
          <span class="sd-kpi-icon"><ReceiptText :size="17" /></span>
          <div><b>{{ today.count }}</b><span>Deposits today</span></div>
        </div>
        <div class="sd-mini tone-amber">
          <span class="sd-kpi-icon"><UserRound :size="17" /></span>
          <div><b class="cd-small">{{ staff.name || '—' }}</b><span>Depositing as {{ staff.label || '' }}</span></div>
        </div>
      </div>

      <section class="sd-panel">
        <div class="sd-panel-head">
          <div><h3 class="sd-panel-title">New cash deposit</h3><p class="sd-panel-sub">Step 1: find the customer &middot; Step 2: enter the cash amount</p></div>
        </div>
        <div class="sd-panel-body">
          <div class="cd-grid">
            <div>
              <div class="sd-field">
                <label>Account number, name, phone or email</label>
                <div class="sd-search" style="max-width:none;">
                  <Search :size="16" />
                  <input v-model="q" type="text" placeholder="e.g. 1234567890 or Priya" @input="onSearch" />
                </div>
              </div>
              <div v-if="searching" class="cd-hint">Searching…</div>
              <div v-else-if="q.trim().length >= 2 && !results.length && !selected" class="cd-hint">No customer found.</div>
              <ul v-if="results.length" class="cd-results">
                <li v-for="c in results" :key="c.customer_id" :class="{ on: selected && selected.customer_id === c.customer_id, off: !c.active }" @click="pick(c)">
                  <span class="sd-person-av" :style="c.segment_color ? { boxShadow: `0 0 0 2px #fff, 0 0 0 4px ${c.segment_color}` } : null">{{ initials(c.name) }}</span>
                  <div class="cd-res-main">
                    <strong>{{ c.name }}</strong>
                    <small>A/c <span class="sd-mono">{{ c.account }}</span> &middot; {{ c.phone }}</small>
                  </div>
                  <span v-if="!c.active" class="sd-status st-blocked">Not active</span>
                  <span v-else class="cd-bal">{{ inr(c.balance) }}</span>
                </li>
              </ul>
            </div>

            <div class="cd-form" :class="{ disabled: !selected }">
              <div v-if="selected" class="cd-selected">
                <BadgeCheck :size="18" />
                <div><strong>{{ selected.name }}</strong><small>A/c <span class="sd-mono">{{ selected.account }}</span> &middot; Balance {{ inr(selected.balance) }}</small></div>
                <button type="button" class="sd-icon-btn" title="Change" @click="clearPick"><X :size="15" /></button>
              </div>
              <div v-else class="cd-hint" style="margin-bottom:12px;">Pehle left side se customer chuno.</div>

              <div class="sd-field">
                <label>Cash amount (₹)</label>
                <input v-model="amount" type="number" min="1" :max="limit - 1" step="0.01" placeholder="e.g. 5000" :disabled="!selected" />
                <div class="cd-chips">
                  <button v-for="a in quick" :key="a" type="button" class="sd-chip" :disabled="!selected" @click="amount = a">{{ inr(a) }}</button>
                </div>
              </div>
              <div class="sd-field">
                <label>Deposited by (person at the counter)</label>
                <input v-model="depositor" type="text" maxlength="100" :placeholder="selected ? selected.name + ' (self)' : 'Customer name'" :disabled="!selected" />
              </div>
              <div class="sd-field">
                <label>Note (optional)</label>
                <input v-model="note" type="text" maxlength="300" placeholder="e.g. Denominations: 10 x 500" :disabled="!selected" />
              </div>
              <div v-if="formError" class="sd-form-error">{{ formError }}</div>
              <button type="button" class="sd-btn sd-btn-success cd-go" :disabled="!selected || !validAmount" @click="confirming = true">
                <Banknote :size="16" /> Deposit {{ validAmount ? inr(amount) : 'cash' }}
              </button>
              <small class="cd-hint d-block" style="margin-top:8px;">Limit: below {{ inr(limit) }} per deposit. Customer ka koi request nahi chahiye.</small>
            </div>
          </div>
        </div>
      </section>

      <section class="sd-panel">
        <div class="sd-panel-head">
          <div><h3 class="sd-panel-title">Recent cash deposits</h3><p class="sd-panel-sub">Har deposit ke saath record hai ki kis staff ne paisa daala</p></div>
          <label class="cd-mine"><input v-model="mineOnly" type="checkbox" @change="loadHistory" /> Only mine</label>
        </div>
        <template v-if="loading"><div class="sd-skel" v-for="n in 3" :key="n"></div></template>
        <div v-else-if="error" class="sd-error"><AlertTriangle :size="18" /><span>{{ error }}</span></div>
        <div v-else-if="!history.length" class="sd-empty">
          <div class="sd-empty-icon"><Banknote :size="26" /></div>
          <h4>No cash deposits yet</h4>
          <p>Deposits you make will show up here.</p>
        </div>
        <div v-else class="table-responsive">
          <table class="sd-table">
            <thead><tr><th>Receipt</th><th>Customer</th><th class="num">Amount</th><th>Deposited by (staff)</th><th>Depositor</th><th>When</th></tr></thead>
            <tbody>
              <tr v-for="h in history" :key="h.id">
                <td><span class="sd-mono">{{ h.receipt_no }}</span></td>
                <td><strong>{{ h.customer_name }}</strong><small class="cd-hint d-block">A/c <span class="sd-mono">{{ h.account }}</span></small></td>
                <td class="num"><strong>{{ inr(h.amount) }}</strong></td>
                <td>{{ h.deposited_by }}</td>
                <td>{{ h.depositor_name }}<small v-if="h.note" class="cd-hint d-block">“{{ h.note }}”</small></td>
                <td><small>{{ h.created_at }}</small></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>

    <!-- Confirm -->
    <div v-if="confirming && selected" class="sd-modal-back" @click.self="confirming = false">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>Deposit {{ inr(amount) }} cash?</h3>
          <button type="button" class="sd-icon-btn" @click="confirming = false"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <p style="margin:0 0 8px;">{{ selected.name }} &middot; A/c <span class="sd-mono">{{ selected.account }}</span></p>
          <p style="margin:0;color:var(--ss-muted);font-size:.9rem;">Cash gin ke confirm karo. Amount turant credit hoga aur transaction mein likha jayega:
            <b>Deposited by {{ staff.name }} ({{ staff.label }})</b>.</p>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="confirming = false">Cancel</button>
          <button type="button" class="sd-btn sd-btn-success" :disabled="busy" @click="doDeposit"><Check :size="15" /> Confirm deposit</button>
        </div>
      </div>
    </div>

    <!-- Receipt -->
    <div v-if="receipt" class="sd-modal-back" @click.self="receipt = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3><CheckCircle2 :size="18" style="color:#16a34a;vertical-align:-3px;" /> Cash deposited</h3>
          <button type="button" class="sd-icon-btn" @click="receipt = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <dl class="cd-receipt">
            <dt>Receipt</dt><dd class="sd-mono">{{ receipt.receipt_no }}</dd>
            <dt>Customer</dt><dd>{{ receipt.customer_name }} (A/c <span class="sd-mono">{{ receipt.account }}</span>)</dd>
            <dt>Amount</dt><dd><b>{{ inr(receipt.amount) }}</b></dd>
            <dt>New balance</dt><dd>{{ inr(receipt.balance_after) }}</dd>
            <dt>Deposited by</dt><dd>{{ receipt.deposited_by }}</dd>
            <dt>Depositor</dt><dd>{{ receipt.depositor_name }}</dd>
            <dt>Date</dt><dd>{{ receipt.created_at }}</dd>
            <dt>Txn ID</dt><dd class="sd-mono cd-uuid">{{ receipt.transaction_uuid }}</dd>
          </dl>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="printReceipt"><Printer :size="15" /> Print</button>
          <button type="button" class="sd-btn sd-btn-primary" @click="receipt = null">Done</button>
        </div>
      </div>
    </div>

    <transition name="sd-fade">
      <div v-if="toast" class="sd-toast" :class="{ error: toast.error }">
        <component :is="toast.error ? AlertTriangle : CheckCircle2" :size="18" />{{ toast.text }}
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import {
  RefreshCw, AlertTriangle, Check, X, CheckCircle2, Banknote, ReceiptText, UserRound, Search, BadgeCheck, ShieldAlert, Printer,
} from "lucide-vue-next";
import { staffApi } from "@/composables/useStaffApi";

const q = ref("");
const results = ref([]);
const searching = ref(false);
const selected = ref(null);
const amount = ref("");
const depositor = ref("");
const note = ref("");
const formError = ref("");
const confirming = ref(false);
const busy = ref(false);
const receipt = ref(null);
const history = ref([]);
const today = ref({ count: 0, total: 0 });
const staff = ref({});
const limit = ref(200000);
const mineOnly = ref(false);
const loading = ref(true);
const error = ref("");
const denied = ref("");
const toast = ref(null);
const quick = [500, 1000, 2000, 5000, 10000];

const initials = (n) => (n || "?").split(" ").filter(Boolean).map((x) => x[0]).join("").toUpperCase().slice(0, 2);
const inr = (v) => "₹" + Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const validAmount = computed(() => Number(amount.value) >= 1 && Number(amount.value) < limit.value);
const showToast = (text, isError = false) => { toast.value = { text, error: isError }; setTimeout(() => (toast.value = null), 2800); };

let timer = null;
const onSearch = () => {
  clearTimeout(timer);
  const term = q.value.trim();
  if (term.length < 2) { results.value = []; return; }
  timer = setTimeout(async () => {
    searching.value = true;
    try { results.value = (await staffApi(`/api/staff/cash-deposit/customers?q=${encodeURIComponent(term)}`)).customers || []; }
    catch (e) { if (e.status === 403) denied.value = e.message + "."; results.value = []; }
    finally { searching.value = false; }
  }, 300);
};
const pick = (c) => {
  if (!c.active) { showToast("Ye account active nahi hai (KYC pending / blocked)", true); return; }
  selected.value = c; formError.value = "";
};
const clearPick = () => { selected.value = null; amount.value = ""; depositor.value = ""; note.value = ""; };

const loadHistory = async () => {
  loading.value = true; error.value = "";
  try {
    const d = await staffApi(`/api/staff/cash-deposits${mineOnly.value ? "?mine=1" : ""}`);
    history.value = d.deposits || [];
    today.value = d.today || today.value;
    staff.value = d.staff || {};
    limit.value = d.limit || limit.value;
  } catch (e) {
    if (e.status === 403) denied.value = "Only the Branch Manager or a Cashier can deposit cash.";
    else error.value = e.message;
  } finally { loading.value = false; }
};

const doDeposit = async () => {
  busy.value = true; formError.value = "";
  try {
    const d = await staffApi("/api/staff/cash-deposit", {
      method: "POST",
      body: { account_number: selected.value.account, amount: Number(amount.value), depositor_name: depositor.value, note: note.value },
    });
    receipt.value = d.deposit;
    confirming.value = false;
    showToast(`${inr(d.deposit.amount)} credited to ${d.deposit.customer_name}`);
    clearPick(); q.value = ""; results.value = [];
    loadHistory();
  } catch (e) { formError.value = e.message; confirming.value = false; } finally { busy.value = false; }
};

const printReceipt = () => {
  const r = receipt.value;
  const w = window.open("", "_blank", "width=420,height=560");
  if (!w) return;
  w.document.write(`<html><head><title>${r.receipt_no}</title><style>body{font-family:Arial;padding:24px}h2{margin:0 0 4px}td{padding:6px 4px;border-bottom:1px solid #eee}</style></head><body>
    <h2>GIRO Bank</h2><div>Cash Deposit Receipt</div><br/><table>
    <tr><td>Receipt</td><td><b>${r.receipt_no}</b></td></tr><tr><td>Customer</td><td>${r.customer_name}</td></tr>
    <tr><td>Account</td><td>${r.account}</td></tr><tr><td>Amount</td><td><b>Rs. ${Number(r.amount).toLocaleString("en-IN")}</b></td></tr>
    <tr><td>Depositor</td><td>${r.depositor_name}</td></tr><tr><td>Deposited by</td><td>${r.deposited_by}</td></tr>
    <tr><td>Date</td><td>${r.created_at}</td></tr><tr><td>Txn ID</td><td style="font-size:11px">${r.transaction_uuid}</td></tr></table></body></html>`);
  w.document.close(); w.print();
};

onMounted(loadHistory);
</script>

<style scoped>
.cd-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 24px; }
@media (max-width: 900px) { .cd-grid { grid-template-columns: 1fr; } }
.cd-hint { color: var(--ss-muted); font-size: .82rem; }
.cd-small { font-size: .95rem; }
.cd-results { list-style: none; margin: 0; padding: 0; border: 1px solid var(--ss-border); border-radius: 12px; overflow: hidden; }
.cd-results li { display: flex; align-items: center; gap: 12px; padding: 10px 12px; cursor: pointer; border-bottom: 1px solid var(--ss-border); }
.cd-results li:last-child { border-bottom: 0; }
.cd-results li:hover { background: rgba(30,167,255,.06); }
.cd-results li.on { background: rgba(22,163,74,.08); }
.cd-results li.off { opacity: .6; cursor: not-allowed; }
.cd-res-main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.cd-res-main small { color: var(--ss-muted); font-size: .78rem; }
.cd-bal { font-weight: 700; font-size: .85rem; }
.cd-form.disabled { opacity: .75; }
.cd-selected { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 12px; margin-bottom: 14px;
  background: rgba(22,163,74,.08); border: 1px solid rgba(22,163,74,.3); color: #166534; }
.cd-selected div { flex: 1; display: flex; flex-direction: column; }
.cd-selected small { color: var(--ss-muted); }
.cd-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.cd-chips .sd-chip { cursor: pointer; border: 1px solid var(--ss-border); }
.cd-go { width: 100%; justify-content: center; }
.cd-mine { font-size: .85rem; color: var(--ss-muted); display: flex; align-items: center; gap: 6px; cursor: pointer; }
.cd-receipt { display: grid; grid-template-columns: 120px 1fr; gap: 8px 12px; margin: 0; }
.cd-receipt dt { color: var(--ss-muted); font-size: .82rem; font-weight: 700; }
.cd-receipt dd { margin: 0; }
.cd-uuid { font-size: .72rem; word-break: break-all; }
.sd-mini.tone-amber .sd-kpi-icon { background: rgba(245,158,11,.14); color: #b45309; }
</style>
