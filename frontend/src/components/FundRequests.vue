<template>
  <div class="sd-page">
    <div class="sd-pagehead">
      <div>
        <h1>Add Money Requests</h1>
        <p>Customers ask to add money (cash, cheque, transfer from another bank). Check the deposit, then approve to credit the account, or reject with a reason. A Manager or any Cashier can do this.</p>
      </div>
      <button type="button" class="sd-btn sd-btn-soft" @click="load"><RefreshCw :size="15" /> Refresh</button>
    </div>

    <div v-if="denied" class="sd-error" style="margin-top: 8px;">
      <ShieldAlert :size="18" />
      <span>{{ denied }} Ask the Branch Manager to set your role to <b>Cashier / Teller</b> on the Employees page.</span>
    </div>

    <template v-else>
      <div class="sd-mini-kpis">
        <div v-for="t in tabs" :key="t.key" class="sd-mini" :class="[t.tone, { on: tab === t.key }]" @click="setTab(t.key)">
          <span class="sd-kpi-icon"><component :is="t.icon" :size="17" /></span>
          <div><b>{{ t.count }}</b><span>{{ t.label }}</span></div>
        </div>
      </div>

      <section class="sd-panel">
        <template v-if="loading"><div class="sd-skel" v-for="n in 3" :key="n"></div></template>
        <div v-else-if="error" class="sd-error"><AlertTriangle :size="18" /><span>{{ error }}</span>
          <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load">Retry</button></div>
        <div v-else-if="!rows.length" class="sd-empty">
          <div class="sd-empty-icon"><Wallet :size="26" /></div>
          <h4>{{ tab === 'Pending' ? 'No requests waiting' : 'Nothing here yet' }}</h4>
          <p>{{ tab === 'Pending' ? 'New add-money requests from customers will show up here.' : 'Decided requests appear in this list.' }}</p>
        </div>
        <div v-else class="table-responsive">
          <table class="sd-table">
            <thead>
              <tr><th>Customer</th><th class="num">Amount</th><th>Mode &amp; reference</th><th>Requested</th><th>Status</th><th class="num">Actions</th></tr>
            </thead>
            <tbody>
              <tr v-for="r in rows" :key="r.id">
                <td>
                  <div class="sd-person">
                    <span class="sd-person-av" :style="r.segment_color ? { boxShadow: `0 0 0 2px #fff, 0 0 0 4px ${r.segment_color}` } : null">{{ initials(r.customer_name) }}</span>
                    <div>
                      <strong>{{ r.customer_name }}</strong>
                      <span v-if="r.segment" class="fr-seg" :style="{ '--seg': r.segment_color }" :title="r.tier_label">{{ r.segment }}</span>
                      <small>A/c <span class="sd-mono">{{ r.account }}</span> &middot; Balance {{ inr(r.balance) }}</small>
                    </div>
                  </div>
                </td>
                <td class="num"><strong class="fr-amt">{{ inr(r.amount) }}</strong></td>
                <td>
                  <div class="fr-mode">{{ r.mode }}</div>
                  <small v-if="r.reference" class="fr-muted">Ref: {{ r.reference }}</small>
                  <small v-if="r.note" class="fr-muted d-block">“{{ r.note }}”</small>
                </td>
                <td><small>#{{ r.id }}<br />{{ r.created_at }}</small></td>
                <td>
                  <span :class="['sd-status', statusClass(r.status)]">{{ r.status }}</span>
                  <small v-if="r.decided_by" class="fr-muted d-block">by {{ r.decided_by }}</small>
                  <small v-if="r.reason" class="fr-reason d-block">{{ r.reason }}</small>
                </td>
                <td>
                  <div v-if="r.status === 'Pending'" class="sd-actions">
                    <button type="button" class="sd-act good" :disabled="busy === r.id" @click="approve(r)"><Check :size="14" /> Approve</button>
                    <button type="button" class="sd-act warn" :disabled="busy === r.id" @click="openReject(r)"><X :size="14" /> Reject</button>
                  </div>
                  <span v-else class="fr-muted">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>

    <!-- Approve confirm -->
    <div v-if="confirming" class="sd-modal-back" @click.self="confirming = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>Approve and credit {{ inr(confirming.amount) }}?</h3>
          <button type="button" class="sd-icon-btn" @click="confirming = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <p style="margin:0 0 8px;">{{ confirming.customer_name }} &middot; A/c <span class="sd-mono">{{ confirming.account }}</span></p>
          <p style="margin:0;color:var(--ss-muted);font-size:.9rem;">{{ confirming.mode }}<template v-if="confirming.reference"> &middot; Ref {{ confirming.reference }}</template>.
            Make sure the money has really been received. The amount is added to the customer's balance right away and they get an email.</p>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="confirming = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-success" :disabled="busy" @click="doApprove"><Check :size="15" /> Approve &amp; credit</button>
        </div>
      </div>
    </div>

    <!-- Reject with reason -->
    <div v-if="rejecting" class="sd-modal-back" @click.self="rejecting = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>Reject request #{{ rejecting.id }}</h3>
          <button type="button" class="sd-icon-btn" @click="rejecting = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <p style="margin:0 0 10px;">{{ rejecting.customer_name }} asked to add {{ inr(rejecting.amount) }} ({{ rejecting.mode }}).</p>
          <div class="sd-field">
            <label>Reason (the customer will see this)</label>
            <div class="fr-reasons">
              <button v-for="x in quickReasons" :key="x" type="button" class="sd-chip" @click="reason = x">{{ x }}</button>
            </div>
            <textarea v-model="reason" class="sd-textarea" rows="3" maxlength="300" placeholder="e.g. Cheque bounced"></textarea>
          </div>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="rejecting = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-danger" :disabled="busy || !reason.trim()" @click="doReject"><X :size="15" /> Reject request</button>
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
  RefreshCw, AlertTriangle, Check, X, CheckCircle2, Wallet, Hourglass, BadgeCheck, Ban, ListChecks, ShieldAlert,
} from "lucide-vue-next";
import { staffApi, refreshStaffCounts } from "@/composables/useStaffApi";

const route = useRoute();
const isManager = route.path.startsWith("/manager-dashboard");
const who = isManager
  ? { role: "manager", staff_id: Number(localStorage.getItem("manager_id")) }
  : { role: "employee", staff_id: Number(localStorage.getItem("employee_id")) };

const rows = ref([]);
const counts = ref({ Pending: 0, Approved: 0, Rejected: 0 });
const tab = ref("Pending");
const loading = ref(true);
const error = ref("");
const denied = ref("");
const busy = ref(null);
const confirming = ref(null);
const rejecting = ref(null);
const reason = ref("");
const toast = ref(null);
const quickReasons = ["Money not received yet", "Cheque bounced", "Reference number does not match", "Amount does not match the deposit"];

const tabs = computed(() => [
  { key: "Pending", label: "Waiting for approval", count: counts.value.Pending, icon: Hourglass, tone: "tone-amber" },
  { key: "Approved", label: "Approved", count: counts.value.Approved, icon: BadgeCheck, tone: "tone-green" },
  { key: "Rejected", label: "Rejected", count: counts.value.Rejected, icon: Ban, tone: "tone-red" },
  { key: "All", label: "All requests", count: counts.value.Pending + counts.value.Approved + counts.value.Rejected, icon: ListChecks, tone: "tone-violet" },
]);

const initials = (n) => (n || "?").split(" ").filter(Boolean).map((x) => x[0]).join("").toUpperCase().slice(0, 2);
const inr = (v) => "₹" + Number(v || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const statusClass = (s) => ({ Pending: "st-pending", Approved: "st-active", Rejected: "st-blocked" }[s] || "st-muted");
const showToast = (text, isError = false) => {
  toast.value = { text, error: isError };
  setTimeout(() => (toast.value = null), 2800);
};

const load = async () => {
  loading.value = true; error.value = "";
  try {
    const d = await staffApi(`/api/staff/fund-requests?role=${who.role}&staff_id=${who.staff_id}&status=${tab.value}`);
    rows.value = d.requests || [];
    counts.value = d.counts || counts.value;
    denied.value = "";
  } catch (e) {
    if (e.status === 403) denied.value = "Only the Branch Manager or a Cashier can approve add-money requests.";
    else error.value = e.message;
  } finally { loading.value = false; }
};
const setTab = (k) => { tab.value = k; load(); };

const approve = (r) => { confirming.value = r; };
const doApprove = async () => {
  const r = confirming.value;
  busy.value = r.id;
  try {
    await staffApi(`/api/staff/fund-requests/${r.id}/approve`, { method: "POST", body: who });
    showToast(`${inr(r.amount)} credited to ${r.customer_name}`);
    confirming.value = null;
    await load(); refreshStaffCounts();
  } catch (e) { showToast(e.message, true); confirming.value = null; load(); } finally { busy.value = null; }
};

const openReject = (r) => { rejecting.value = r; reason.value = ""; };
const doReject = async () => {
  const r = rejecting.value;
  busy.value = r.id;
  try {
    await staffApi(`/api/staff/fund-requests/${r.id}/reject`, { method: "POST", body: { ...who, reason: reason.value } });
    showToast(`Request #${r.id} rejected`);
    rejecting.value = null;
    await load(); refreshStaffCounts();
  } catch (e) { showToast(e.message, true); rejecting.value = null; load(); } finally { busy.value = null; }
};

onMounted(load);
</script>

<style scoped>
.fr-amt { font-size: 1rem; }
.fr-seg { margin-left: 6px; font-size: .68rem; font-weight: 800; color: var(--seg); border: 1px solid color-mix(in srgb, var(--seg) 40%, #fff);
  background: color-mix(in srgb, var(--seg) 12%, #fff); border-radius: 999px; padding: 1px 8px; vertical-align: middle; }
.fr-mode { font-weight: 700; font-size: .86rem; }
.fr-muted { color: var(--ss-muted); font-size: .78rem; }
.fr-reason { color: #dc2626; font-size: .76rem; max-width: 220px; }
.fr-reasons { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
.fr-reasons .sd-chip { cursor: pointer; border: 1px solid var(--ss-border); }
.sd-mini.tone-amber .sd-kpi-icon { background: rgba(245,158,11,.14); color: #b45309; }
</style>
