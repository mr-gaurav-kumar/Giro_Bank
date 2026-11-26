<template>
  <div class="sd-page">
    <div class="sd-pagehead">
      <div>
        <h1>Customers</h1>
        <p v-if="isManager">Onboard customers through KYC, set each customer's category, and block, unblock or remove accounts.</p>
        <p v-else>See every customer with their category and balance band, so you know who you are serving.</p>
      </div>
      <router-link v-if="isManager" to="/manager-dashboard/pending-kyc" class="sd-btn sd-btn-primary"><FileCheck2 :size="16" /> Open KYC review</router-link>
    </div>

    <div class="sd-mini-kpis">
      <div v-for="t in tabs" :key="t.key" class="sd-mini" :class="[t.tone, { on: tab === t.key }]" @click="tab = t.key">
        <span class="sd-kpi-icon"><component :is="t.icon" :size="17" /></span>
        <div><b>{{ t.count }}</b><span>{{ t.label }}</span></div>
      </div>
    </div>

    <!-- Staff-only colour key. Customers see only the colour and dots, never these names. -->
    <section class="sd-panel cs-key">
      <div class="cs-key-head">
        <span class="cs-key-title"><Palette :size="15" /> Customer category key</span>
        <small>Staff only. Customers see just a coloured accent and dots on their cards, with no names.</small>
      </div>
      <div class="cs-key-row">
        <button v-for="sg in segments" :key="sg.name" type="button" class="cs-key-chip" :class="{ on: segFilter === sg.name }"
          :style="{ '--seg': sg.color }" @click="segFilter = segFilter === sg.name ? '' : sg.name">
          <i></i>{{ sg.name }}<b>{{ segCount(sg.name) }}</b>
        </button>
        <span class="cs-key-sep"></span>
        <span v-for="t in tiers" :key="t.level" class="cs-key-tier">
          <span class="cs-pips"><i v-for="n in 3" :key="n" :class="{ on: n <= t.level }"></i></span>{{ t.label }}
        </span>
      </div>
    </section>

    <section class="sd-panel">
      <div class="sd-toolbar">
        <div class="sd-search">
          <Search :size="15" />
          <input v-model="q" type="text" placeholder="Search name, email, phone or account no." />
        </div>
        <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load"><RefreshCw :size="14" /> Refresh</button>
      </div>

      <template v-if="loading"><div class="sd-skel" v-for="n in 3" :key="n"></div></template>
      <div v-else-if="error" class="sd-error"><AlertTriangle :size="18" /><span>{{ error }}</span>
        <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load">Retry</button></div>
      <div v-else-if="!filtered.length" class="sd-empty">
        <div class="sd-empty-icon"><UserRound :size="26" /></div>
        <h4>No customers here</h4>
        <p>{{ customers.length ? 'Try another filter or search.' : 'Customers appear once they sign up.' }}</p>
      </div>
      <div v-else class="table-responsive">
        <table class="sd-table">
          <thead>
            <tr><th>Customer</th><th>Category</th><th>Phone</th><th>Account</th><th class="num">Balance</th><th>Status</th><th class="num">Actions</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in filtered" :key="c.id">
              <td>
                <div class="sd-person">
                  <span class="sd-person-av cs-av" :style="{ '--seg': c.segment_color }">{{ initials(c.name) }}</span>
                  <div>
                    <strong>{{ c.name }}</strong>
                    <span v-if="c.open_remarks" class="sd-status st-pending ms-2" style="font-size:.68rem;padding:2px 8px;">{{ c.open_remarks }} request{{ c.open_remarks > 1 ? 's' : '' }} open</span>
                    <small>{{ c.email }} &middot; ID {{ c.id }}</small>
                  </div>
                </div>
              </td>
              <td>
                <div class="cs-seg" :style="{ '--seg': c.segment_color }">
                  <select v-if="isManager" class="cs-seg-select" :value="c.segment" :disabled="busy === c.id" title="Change category"
                    @change="setSegment(c, $event.target.value)">
                    <option v-for="sg in segments" :key="sg.name" :value="sg.name">{{ sg.name }}</option>
                  </select>
                  <span v-else class="cs-seg-badge">{{ c.segment }}</span>
                  <small class="cs-tier"><span class="cs-pips"><i v-for="n in 3" :key="n" :class="{ on: n <= c.tier }"></i></span>{{ c.tier_label }}</small>
                </div>
              </td>
              <td>{{ c.phone }}</td>
              <td><span v-if="c.account_number" class="sd-mono">{{ c.account_number }}</span><span v-else style="color:var(--ss-muted)">Not opened</span></td>
              <td class="num">{{ c.balance != null ? inr(c.balance) : '—' }}</td>
              <td><span :class="['sd-status', statusClass(c.status)]">{{ c.status }}</span></td>
              <td>
                <span v-if="!isManager" class="cs-view">View only</span>
                <div v-else class="sd-actions">
                  <template v-if="c.status === 'KYC review'">
                    <button type="button" class="sd-act good" :disabled="busy === c.id" @click="approveKyc(c)"><Check :size="14" /> Approve KYC</button>
                    <router-link to="/manager-dashboard/pending-kyc" class="sd-act"><Eye :size="14" /> Review</router-link>
                  </template>
                  <button v-else-if="c.status === 'Active'" type="button" class="sd-act warn" :disabled="busy === c.id" @click="setStatus(c, 'block')"><Ban :size="14" /> Block</button>
                  <button v-else-if="c.status === 'Blocked'" type="button" class="sd-act good" :disabled="busy === c.id" @click="setStatus(c, 'unblock')"><Unlock :size="14" /> Unblock</button>
                  <button type="button" class="sd-act" title="Ask this customer for a document or update" @click="openRemarks(c)"><MessageSquarePlus :size="14" /> Remark</button>
                  <button type="button" class="sd-icon-btn danger" title="Remove customer" @click="askRemove(c)"><Trash2 :size="15" /></button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Remarks: requests the bank sends to the customer -->
    <div v-if="remarkFor" class="sd-modal-back" @click.self="remarkFor = null">
      <div class="sd-modal" style="max-width: 620px;">
        <div class="sd-modal-head">
          <div>
            <h3>Send a request to {{ remarkFor.name }}</h3>
            <small style="color: var(--ss-muted);">The customer sees only the message, on their dashboard and by email.</small>
          </div>
          <button type="button" class="sd-icon-btn" @click="remarkFor = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body" style="max-height: 70vh; overflow-y: auto;">
          <div class="sd-field-row">
            <div class="sd-field">
              <label>Type of request</label>
              <select v-model="remark.category">
                <option>Document required</option><option>Update details</option><option>Account review</option><option>General</option>
              </select>
            </div>
            <div class="sd-field">
              <label>Assign follow-up to (optional)</label>
              <select v-model="remark.employee_id">
                <option value="">No employee</option>
                <option v-for="e in activeEmployees" :key="e.id" :value="e.id">{{ e.name }}{{ e.designation ? " · " + e.designation : "" }}</option>
              </select>
            </div>
          </div>
          <div class="sd-field">
            <label>Message to the customer</label>
            <textarea v-model="remark.message" rows="3" class="sd-textarea" placeholder="e.g. Please upload a clear copy of your PAN card. The current one is not readable."></textarea>
            <div class="d-flex flex-wrap gap-1 mt-2">
              <button v-for="q in quick" :key="q" type="button" class="sd-chip" @click="remark.message = q">{{ q }}</button>
            </div>
          </div>
          <div class="sd-field">
            <label>Internal note for staff (optional, customer can't see it)</label>
            <input v-model="remark.internal_note" type="text" placeholder="e.g. Signature mismatch on form, check with branch" />
          </div>
          <div v-if="remark.employee_id" class="sd-field-row">
            <div class="sd-field"><label>Follow-up due</label><input v-model="remark.due_date" type="date" /></div>
            <div class="sd-field">
              <label>Priority</label>
              <select v-model="remark.priority"><option>High</option><option>Medium</option><option>Low</option></select>
            </div>
          </div>
          <p v-if="formError" class="sd-form-error">{{ formError }}</p>

          <div class="sd-remark-history">
            <h4>Earlier requests</h4>
            <p v-if="remarksLoading" style="color: var(--ss-muted);">Loading…</p>
            <p v-else-if="!remarks.length" style="color: var(--ss-muted); font-size: .85rem;">No requests sent to this customer yet.</p>
            <div v-for="r in remarks" :key="r.id" class="sd-remark" :class="{ done: r.status === 'Resolved' }">
              <div class="d-flex justify-content-between gap-2 align-items-start">
                <div>
                  <span :class="['sd-status', r.status === 'Open' ? 'st-pending' : 'st-active']">{{ r.status }}</span>
                  <strong class="ms-2" style="font-size:.85rem;">{{ r.category }}</strong>
                  <small class="ms-2" style="color: var(--ss-muted);">{{ fmtDate(r.created_at) }}</small>
                </div>
                <div class="d-flex gap-1">
                  <button v-if="r.status === 'Open'" type="button" class="sd-act good" @click="setRemark(r, 'Resolved')"><Check :size="13" /> Resolved</button>
                  <button v-else type="button" class="sd-act" @click="setRemark(r, 'Open')"><RotateCcw :size="13" /> Reopen</button>
                  <button type="button" class="sd-icon-btn danger" title="Delete" @click="deleteRemark(r)"><Trash2 :size="14" /></button>
                </div>
              </div>
              <p class="mb-1 mt-2">{{ r.message }}</p>
              <small style="color: var(--ss-muted);">
                <span v-if="r.employee">Follow-up: {{ r.employee }}</span><span v-else>No employee assigned</span>
                <span v-if="r.internal_note"> &middot; Note: {{ r.internal_note }}</span>
              </small>
            </div>
          </div>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="remarkFor = null">Close</button>
          <button type="button" class="sd-btn sd-btn-primary" :disabled="saving || !remark.message.trim()" @click="sendRemark">
            <Send :size="15" /> {{ saving ? 'Sending…' : 'Send to customer' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Remove -->
    <div v-if="removing" class="sd-modal-back" @click.self="removing = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>Remove customer?</h3>
          <button type="button" class="sd-icon-btn" @click="removing = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <p style="margin:0 0 12px;">
            This permanently deletes <strong>{{ removing.name }}</strong>, their KYC, account
            <span v-if="removing.account_number" class="sd-mono">{{ removing.account_number }}</span>, transactions and requests.
            This cannot be undone. To stop access for now, use <strong>Block</strong> instead.
          </p>
          <div class="sd-field">
            <label>Type the customer's name to confirm</label>
            <input v-model="confirmText" type="text" :placeholder="removing.name" />
          </div>
          <p v-if="formError" class="sd-form-error">{{ formError }}</p>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="removing = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-danger" :disabled="saving || confirmText.trim() !== removing.name" @click="remove">
            {{ saving ? 'Removing…' : 'Remove permanently' }}
          </button>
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
import { useRoute } from "vue-router";
import {
  FileCheck2, Search, RefreshCw, AlertTriangle, UserRound, Check, Eye, Ban, Unlock, Trash2, X,
  CheckCircle2, Users, UserCheck, ShieldOff, MessageSquarePlus, Send, RotateCcw, Palette,
} from "lucide-vue-next";
import { staffApi, refreshStaffCounts } from "@/composables/useStaffApi";

const isManager = useRoute().path.startsWith("/manager-dashboard");
const customers = ref([]);
const segments = ref([
  { name: "Normal", color: "#64748b" }, { name: "Salaried", color: "#2563eb" }, { name: "Student", color: "#0d9488" },
  { name: "Premium", color: "#c9a227" }, { name: "HNI", color: "#7c3aed" },
]);
const tiers = ref([{ level: 1, label: "Below ₹10L" }, { level: 2, label: "₹10L to ₹50L" }, { level: 3, label: "Above ₹50L" }]);
const segFilter = ref("");
const segCount = (name) => customers.value.filter((c) => c.segment === name).length;
const loading = ref(true);
const error = ref("");
const tab = ref("all");
const q = ref("");
const busy = ref(null);
const removing = ref(null);
const confirmText = ref("");
const formError = ref("");
const saving = ref(false);
const toast = ref(null);

const count = (s) => customers.value.filter((c) => c.status === s).length;
const tabs = computed(() => [
  { key: "all", label: "All customers", count: customers.value.length, icon: Users, tone: "tone-violet" },
  { key: "KYC review", label: "Waiting for KYC approval", count: count("KYC review"), icon: FileCheck2, tone: "tone-blue" },
  { key: "Active", label: "Active accounts", count: count("Active"), icon: UserCheck, tone: "tone-green" },
  { key: "Blocked", label: "Blocked", count: count("Blocked"), icon: ShieldOff, tone: "tone-red" },
]);

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase();
  return customers.value.filter(
    (c) =>
      (tab.value === "all" || c.status === tab.value) &&
      (!segFilter.value || c.segment === segFilter.value) &&
      (!s || [c.name, c.email, c.phone, c.account_number].some((v) => (v || "").toString().toLowerCase().includes(s)))
  );
});

const initials = (n) => (n || "?").split(" ").filter(Boolean).map((x) => x[0]).join("").toUpperCase().slice(0, 2);
const inr = (v) => "₹" + Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const statusClass = (s) =>
  ({ Active: "st-active", Blocked: "st-blocked", "KYC review": "st-review", "KYC rejected": "st-pending" }[s] || "st-muted");

const showToast = (text, isError = false) => {
  toast.value = { text, error: isError };
  setTimeout(() => (toast.value = null), 2800);
};

const load = async () => {
  loading.value = true;
  error.value = "";
  try {
    const [list, key] = await Promise.all([
      staffApi(isManager ? "/api/manager/customers" : "/api/staff/customers"),
      staffApi("/api/staff/segments").catch(() => null),
    ]);
    customers.value = list;
    if (key) { segments.value = key.segments; tiers.value = key.tiers; }
  } catch (e) {
    error.value = "Couldn't load customers. Is the backend running on port 5000?";
  } finally {
    loading.value = false;
  }
};

const setStatus = async (c, action) => {
  busy.value = c.id;
  try {
    const d = await staffApi(`/api/manager/customers/${c.id}/status`, { method: "PUT", body: { action } });
    Object.assign(c, d.customer);
    showToast(action === "block" ? `${c.name} is blocked from logging in` : `${c.name} can log in again`);
  } catch (e) {
    showToast(e.message, true);
  } finally {
    busy.value = null;
  }
};

const setSegment = async (c, segment) => {
  if (segment === c.segment) return;
  busy.value = c.id;
  try {
    const d = await staffApi(`/api/manager/customers/${c.id}/segment`, { method: "PUT", body: { segment } });
    Object.assign(c, d.customer);
    showToast(d.message);
  } catch (e) {
    showToast(e.message, true);
    await load();
  } finally {
    busy.value = null;
  }
};

const approveKyc = async (c) => {
  busy.value = c.id;
  try {
    const d = await staffApi(`/manager/kyc/approve/${c.kyc_id}`, { method: "POST", body: {} });
    showToast(`KYC approved. Account ${d.account_number} opened`);
    await load();
    refreshStaffCounts();
  } catch (e) {
    showToast(e.message, true);
  } finally {
    busy.value = null;
  }
};

const askRemove = (c) => {
  confirmText.value = "";
  formError.value = "";
  removing.value = c;
};

const remove = async () => {
  saving.value = true;
  formError.value = "";
  try {
    await staffApi(`/api/manager/customers/${removing.value.id}`, { method: "DELETE" });
    showToast(`${removing.value.name} removed`);
    removing.value = null;
    await load();
    refreshStaffCounts();
  } catch (e) {
    formError.value = e.message;
  } finally {
    saving.value = false;
  }
};

// ---- Remarks (bank requests to the customer) ----
const remarkFor = ref(null);
const remarks = ref([]);
const remarksLoading = ref(false);
const employees = ref([]);
const activeEmployees = computed(() => employees.value.filter((e) => e.status === "Active"));
const blankRemark = () => ({ category: "Document required", message: "", internal_note: "", employee_id: "", due_date: "", priority: "Medium" });
const remark = ref(blankRemark());
const quick = [
  "Please upload a clear copy of your PAN card.",
  "Please submit a recent address proof (utility bill or rent agreement).",
  "Please update your mobile number and email in your profile.",
  "Please visit the branch to complete your signature verification.",
];
const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "");

const openRemarks = async (c) => {
  remarkFor.value = c;
  remark.value = blankRemark();
  formError.value = "";
  remarksLoading.value = true;
  try {
    const [r, e] = await Promise.all([
      staffApi(`/api/manager/customers/${c.id}/remarks`),
      employees.value.length ? Promise.resolve(employees.value) : staffApi("/api/manager/employees"),
    ]);
    remarks.value = r;
    employees.value = e;
  } catch (err) {
    formError.value = err.message;
  } finally {
    remarksLoading.value = false;
  }
};

const sendRemark = async () => {
  saving.value = true;
  formError.value = "";
  try {
    const body = { ...remark.value, manager_id: Number(localStorage.getItem("manager_id")) || null };
    if (!body.employee_id) { delete body.employee_id; delete body.due_date; }
    const d = await staffApi(`/api/manager/customers/${remarkFor.value.id}/remarks`, { method: "POST", body });
    remarks.value.unshift(d.remark);
    remarkFor.value.open_remarks = (remarkFor.value.open_remarks || 0) + 1;
    remark.value = blankRemark();
    showToast(d.remark.employee ? `Request sent. ${d.remark.employee} will follow up` : "Request sent to the customer");
    refreshStaffCounts();
  } catch (err) {
    formError.value = err.message;
  } finally {
    saving.value = false;
  }
};

const setRemark = async (r, status) => {
  try {
    const d = await staffApi(`/api/manager/remarks/${r.id}`, { method: "PUT", body: { status } });
    Object.assign(r, d.remark);
    remarkFor.value.open_remarks = remarks.value.filter((x) => x.status === "Open").length;
  } catch (err) {
    showToast(err.message, true);
  }
};

const deleteRemark = async (r) => {
  try {
    await staffApi(`/api/manager/remarks/${r.id}`, { method: "DELETE" });
    remarks.value = remarks.value.filter((x) => x.id !== r.id);
    remarkFor.value.open_remarks = remarks.value.filter((x) => x.status === "Open").length;
  } catch (err) {
    showToast(err.message, true);
  }
};

onMounted(load);
</script>

<style scoped>
.cs-key { padding: 14px 18px; margin-bottom: 14px; }
.cs-key-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 14px; margin-bottom: 10px; }
.cs-key-title { display: inline-flex; align-items: center; gap: 6px; font-weight: 800; font-size: .9rem; color: var(--ss-text, #0b1f3a); }
.cs-key-head small { color: var(--ss-muted); font-size: .78rem; }
.cs-key-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.cs-key-chip { display: inline-flex; align-items: center; gap: 7px; border: 1px solid var(--ss-border, #e2e8f0); background: #fff;
  border-radius: 999px; padding: 5px 12px 5px 8px; font-size: .8rem; font-weight: 700; color: #1e293b; cursor: pointer; }
.cs-key-chip i { width: 12px; height: 12px; border-radius: 50%; background: var(--seg); box-shadow: 0 0 0 3px color-mix(in srgb, var(--seg) 22%, transparent); }
.cs-key-chip b { font-size: .72rem; color: var(--ss-muted); font-weight: 700; }
.cs-key-chip.on { border-color: var(--seg); background: color-mix(in srgb, var(--seg) 10%, #fff); }
.cs-key-sep { width: 1px; height: 22px; background: var(--ss-border, #e2e8f0); margin: 0 4px; }
.cs-key-tier { display: inline-flex; align-items: center; gap: 6px; font-size: .78rem; color: #475569; font-weight: 600; margin-right: 6px; }
.cs-pips { display: inline-flex; gap: 3px; }
.cs-pips i { width: 6px; height: 6px; border-radius: 50%; background: #cbd5e1; }
.cs-pips i.on { background: #0b1f3a; }
.cs-av { box-shadow: 0 0 0 2px #fff, 0 0 0 4px var(--seg); }
.cs-seg { display: flex; flex-direction: column; gap: 4px; min-width: 128px; }
.cs-seg-badge, .cs-seg-select { align-self: flex-start; font-size: .76rem; font-weight: 800; color: var(--seg);
  background: color-mix(in srgb, var(--seg) 12%, #fff); border: 1px solid color-mix(in srgb, var(--seg) 40%, #fff); border-radius: 999px; padding: 3px 10px; }
.cs-seg-select { cursor: pointer; padding-right: 6px; outline: none; }
.cs-tier { display: inline-flex; align-items: center; gap: 6px; color: var(--ss-muted); font-size: .74rem; white-space: nowrap; }
.cs-view { color: var(--ss-muted); font-size: .8rem; }
</style>
