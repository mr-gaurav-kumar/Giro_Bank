<template>
  <div class="sd-page">
    <div class="sd-pagehead">
      <div>
        <h1>Employees</h1>
        <p>Approve new staff, block or remove access, and keep details up to date.</p>
      </div>
      <button type="button" class="sd-btn sd-btn-primary" @click="openAdd"><UserPlus :size="16" /> Onboard employee</button>
    </div>

    <div class="sd-mini-kpis">
      <div v-for="t in tabs" :key="t.key" class="sd-mini" :class="[t.tone, { on: tab === t.key }]" @click="tab = t.key">
        <span class="sd-kpi-icon">
          <component :is="t.icon" :size="17" />
        </span>
        <div><b>{{ t.count }}</b><span>{{ t.label }}</span></div>
      </div>
    </div>

    <div v-if="counts.Pending" class="sd-callout">
      <Clock :size="18" />
      {{ counts.Pending }} new {{ counts.Pending === 1 ? 'employee is' : 'employees are' }} waiting for your approval before they can log in.
      <button v-if="tab !== 'Pending'" type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="tab = 'Pending'">Review now</button>
    </div>

    <section class="sd-panel">
      <div class="sd-toolbar">
        <div class="sd-search">
          <Search :size="15" />
          <input v-model="q" type="text" placeholder="Search by name or email" />
        </div>
        <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load"><RefreshCw :size="14" /> Refresh</button>
      </div>

      <template v-if="loading"><div class="sd-skel" v-for="n in 3" :key="n"></div></template>
      <div v-else-if="error" class="sd-error"><AlertTriangle :size="18" /><span>{{ error }}</span>
        <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load">Retry</button></div>
      <div v-else-if="!filtered.length" class="sd-empty">
        <div class="sd-empty-icon"><Users :size="26" /></div>
        <h4>No employees here</h4>
        <p>{{ employees.length ? 'Try another filter or search.' : 'Onboard your first employee to get started.' }}</p>
      </div>
      <div v-else class="table-responsive">
        <table class="sd-table">
          <thead>
            <tr><th>Employee</th><th>Role</th><th>Contact</th><th>Status</th><th class="num">Open</th><th class="num">Done</th><th>Joined</th><th class="num">Actions</th></tr>
          </thead>
          <tbody>
            <tr v-for="e in filtered" :key="e.id">
              <td>
                <div class="sd-person">
                  <span class="sd-person-av">{{ initials(e.name) }}</span>
                  <div><strong>{{ e.name }}</strong><small>{{ e.email }} &middot; ID {{ e.id }}</small></div>
                </div>
              </td>
              <td>
                <button v-if="e.designation" type="button" class="sd-role" title="Change role" @click="openRole(e)">
                  <Briefcase :size="13" /> {{ e.designation }}
                </button>
                <button v-else type="button" class="sd-role empty" @click="openRole(e)"><Plus :size="13" /> Assign role</button>
              </td>
              <td>{{ e.contact_number }}</td>
              <td><span :class="['sd-status', statusClass(e.status)]">{{ e.status === 'Pending' ? 'Awaiting approval' : e.status }}</span></td>
              <td class="num">{{ e.pending }}</td>
              <td class="num">{{ e.completed }}</td>
              <td>{{ fmt(e.joined) }}</td>
              <td>
                <div class="sd-actions">
                  <template v-if="e.status === 'Pending'">
                    <button type="button" class="sd-act good" :disabled="busy === e.id" @click="setStatus(e, 'Active')"><Check :size="14" /> Approve</button>
                    <button type="button" class="sd-act warn" :disabled="busy === e.id" @click="askRemove(e)"><X :size="14" /> Reject</button>
                  </template>
                  <template v-else>
                    <button v-if="e.status === 'Active'" type="button" class="sd-act warn" :disabled="busy === e.id" @click="setStatus(e, 'Blocked')"><Ban :size="14" /> Block</button>
                    <button v-else type="button" class="sd-act good" :disabled="busy === e.id" @click="setStatus(e, 'Active')"><Unlock :size="14" /> Unblock</button>
                    <button type="button" class="sd-icon-btn" title="Edit" @click="openEdit(e)"><Pencil :size="15" /></button>
                    <button type="button" class="sd-icon-btn danger" title="Remove" @click="askRemove(e)"><Trash2 :size="15" /></button>
                  </template>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Add / edit -->
    <div v-if="form" class="sd-modal-back" @click.self="form = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>{{ form.id ? 'Edit employee' : 'Onboard a new employee' }}</h3>
          <button type="button" class="sd-icon-btn" @click="form = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <div class="sd-field"><label>Full name</label><input v-model="form.name" type="text" placeholder="e.g. Priya Sharma" /></div>
          <div class="sd-field"><label>Work email</label><input v-model="form.email" type="email" placeholder="name@giro.com" /></div>
          <div class="sd-field">
            <label>Role</label>
            <select v-model="form.roleChoice">
              <option value="">Not assigned yet</option>
              <option v-for="r in roles" :key="r" :value="r">{{ r }}</option>
              <option value="__other">Other (type a new role)</option>
            </select>
            <input v-if="form.roleChoice === '__other'" v-model="form.roleCustom" type="text" maxlength="60" placeholder="e.g. Forex Desk Officer" style="margin-top:8px;" />
          </div>
          <div class="sd-field-row">
            <div class="sd-field"><label>Phone</label><input v-model="form.contact_number" type="tel" placeholder="10-digit number" /></div>
            <div class="sd-field">
              <label>{{ form.id ? 'New password (optional)' : 'Temporary password' }}</label>
              <input v-model="form.password" type="text" :placeholder="form.id ? 'Leave blank to keep' : 'Min 6 characters'" />
            </div>
          </div>
          <p v-if="!form.id" style="font-size:.8rem;color:var(--ss-muted);margin:0;">Employees you add here are active right away. Share the email and password with them.</p>
          <p v-if="formError" class="sd-form-error">{{ formError }}</p>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="form = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-primary" :disabled="saving" @click="save">{{ saving ? 'Saving…' : (form.id ? 'Save changes' : 'Add employee') }}</button>
        </div>
      </div>
    </div>

    <!-- Assign role -->
    <div v-if="roleForm" class="sd-modal-back" @click.self="roleForm = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>Assign role to {{ roleForm.name }}</h3>
          <button type="button" class="sd-icon-btn" @click="roleForm = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <p style="margin:0 0 12px;font-size:.85rem;color:var(--ss-muted);">Pick the job this employee does at the branch. It shows on their portal and when you assign tasks.</p>
          <div class="sd-role-grid">
            <button v-for="r in roles" :key="r" type="button" class="sd-chip" :class="{ on: roleForm.roleChoice === r }" @click="roleForm.roleChoice = r">{{ r }}</button>
            <button type="button" class="sd-chip" :class="{ on: roleForm.roleChoice === '__other' }" @click="roleForm.roleChoice = '__other'">+ Other</button>
          </div>
          <div v-if="roleForm.roleChoice === '__other'" class="sd-field" style="margin-top:12px;">
            <label>New role</label>
            <input v-model="roleForm.roleCustom" type="text" maxlength="60" placeholder="e.g. Forex Desk Officer" />
          </div>
          <p v-if="formError" class="sd-form-error">{{ formError }}</p>
        </div>
        <div class="sd-modal-foot">
          <button v-if="roleForm.current" type="button" class="sd-btn sd-btn-soft" style="margin-right:auto;" :disabled="saving" @click="saveRole(true)">Remove role</button>
          <button type="button" class="sd-btn sd-btn-soft" @click="roleForm = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-primary" :disabled="saving" @click="saveRole(false)">{{ saving ? 'Saving…' : 'Save role' }}</button>
        </div>
      </div>
    </div>

    <!-- Remove -->
    <div v-if="removing" class="sd-modal-back" @click.self="removing = null">
      <div class="sd-modal">
        <div class="sd-modal-head">
          <h3>{{ removing.status === 'Pending' ? 'Reject this request?' : 'Remove employee?' }}</h3>
          <button type="button" class="sd-icon-btn" @click="removing = null"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body">
          <p style="margin:0 0 12px;"><strong>{{ removing.name }}</strong> ({{ removing.email }}) will lose access to the staff portal. This cannot be undone.</p>
          <div v-if="removing.total" class="sd-field">
            <label>Hand over their {{ removing.total }} task(s) to</label>
            <select v-model="reassignTo">
              <option value="" disabled>Choose an employee</option>
              <option v-for="o in others" :key="o.id" :value="o.id">{{ o.name }}</option>
            </select>
          </div>
          <p v-if="formError" class="sd-form-error">{{ formError }}</p>
        </div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="removing = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-danger" :disabled="saving || (removing.total && !reassignTo)" @click="remove">
            {{ saving ? 'Removing…' : (removing.status === 'Pending' ? 'Reject' : 'Remove') }}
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
import {
  UserPlus, Users, Clock, Search, RefreshCw, AlertTriangle, Check, X, Ban, Unlock, Pencil, Trash2,
  CheckCircle2, UserCheck, ShieldOff, Briefcase, Plus,
} from "lucide-vue-next";
import { staffApi, refreshStaffCounts } from "@/composables/useStaffApi";

const employees = ref([]);
const loading = ref(true);
const error = ref("");
const tab = ref("all");
const q = ref("");
const busy = ref(null);
const form = ref(null);
const formError = ref("");
const saving = ref(false);
const removing = ref(null);
const reassignTo = ref("");
const toast = ref(null);
const roles = ref([]);
const roleForm = ref(null);

// "roleChoice" is a value from the list, "__other" for a typed role, or "" for none
const choiceFor = (designation) => (!designation ? "" : roles.value.includes(designation) ? designation : "__other");
const pickedRole = (f) => (f.roleChoice === "__other" ? (f.roleCustom || "").trim() : f.roleChoice);

const counts = computed(() => {
  const c = { Active: 0, Pending: 0, Blocked: 0 };
  employees.value.forEach((e) => (c[e.status] = (c[e.status] || 0) + 1));
  return c;
});

const tabs = computed(() => [
  { key: "all", label: "All staff", count: employees.value.length, icon: Users, tone: "tone-violet" },
  { key: "Pending", label: "Awaiting approval", count: counts.value.Pending, icon: Clock, tone: "tone-amber" },
  { key: "Active", label: "Active", count: counts.value.Active, icon: UserCheck, tone: "tone-green" },
  { key: "Blocked", label: "Blocked", count: counts.value.Blocked, icon: ShieldOff, tone: "tone-red" },
]);

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase();
  return employees.value.filter(
    (e) => (tab.value === "all" || e.status === tab.value) &&
      (!s || e.name.toLowerCase().includes(s) || e.email.toLowerCase().includes(s) || (e.designation || "").toLowerCase().includes(s))
  );
});

const others = computed(() => employees.value.filter((e) => removing.value && e.id !== removing.value.id && e.status === "Active"));

const initials = (n) => (n || "?").split(" ").filter(Boolean).map((x) => x[0]).join("").toUpperCase().slice(0, 2);
const fmt = (d) => (d ? new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "—");
const statusClass = (s) => ({ Active: "st-active", Pending: "st-pending", Blocked: "st-blocked" }[s] || "st-muted");

const showToast = (text, isError = false) => {
  toast.value = { text, error: isError };
  setTimeout(() => (toast.value = null), 2800);
};

const load = async () => {
  loading.value = true;
  error.value = "";
  try {
    const [list, roleList] = await Promise.all([
      staffApi("/api/manager/employees"),
      staffApi("/api/manager/employee-roles").catch(() => roles.value),
    ]);
    employees.value = list;
    roles.value = roleList;
  } catch (e) {
    error.value = "Couldn't load employees. Is the backend running on port 5000?";
  } finally {
    loading.value = false;
  }
};

const setStatus = async (emp, status) => {
  busy.value = emp.id;
  try {
    await staffApi(`/api/manager/employees/${emp.id}`, { method: "PUT", body: { status } });
    emp.status = status;
    showToast(status === "Active" ? `${emp.name} can now log in` : `${emp.name} has been blocked`);
    refreshStaffCounts();
  } catch (e) {
    showToast(e.message, true);
  } finally {
    busy.value = null;
  }
};

const openAdd = () => {
  formError.value = "";
  form.value = { name: "", email: "", contact_number: "", password: "", roleChoice: "", roleCustom: "" };
};
const openEdit = (e) => {
  formError.value = "";
  form.value = {
    id: e.id, name: e.name, email: e.email, contact_number: e.contact_number, password: "",
    roleChoice: choiceFor(e.designation), roleCustom: e.designation || "",
  };
};
const openRole = (e) => {
  formError.value = "";
  roleForm.value = { id: e.id, name: e.name, current: e.designation, roleChoice: choiceFor(e.designation), roleCustom: e.designation || "" };
};
const saveRole = async (clear) => {
  const f = roleForm.value;
  const designation = clear ? "" : pickedRole(f);
  if (!clear && !designation) {
    formError.value = "Choose a role or type a new one.";
    return;
  }
  saving.value = true;
  formError.value = "";
  try {
    await staffApi(`/api/manager/employees/${f.id}`, { method: "PUT", body: { designation } });
    roleForm.value = null;
    showToast(clear ? `Role removed for ${f.name}` : `${f.name} is now ${designation}`);
    await load();
  } catch (err) {
    formError.value = err.message;
  } finally {
    saving.value = false;
  }
};

const save = async () => {
  formError.value = "";
  const f = form.value;
  if (f.roleChoice === "__other" && !(f.roleCustom || "").trim()) {
    formError.value = "Type the new role, or pick one from the list.";
    return;
  }
  if (!f.name || !f.email || !f.contact_number || (!f.id && (f.password || "").length < 6)) {
    formError.value = f.id ? "Name, email and phone are required." : "Fill all fields. Password needs at least 6 characters.";
    return;
  }
  saving.value = true;
  try {
    if (f.id) {
      await staffApi(`/api/manager/employees/${f.id}`, { method: "PUT", body: { ...f, designation: pickedRole(f) } });
      showToast("Employee details saved");
    } else {
      await staffApi("/api/manager/employees", { method: "POST", body: { ...f, designation: pickedRole(f) } });
      showToast(`${f.name} has been onboarded`);
    }
    form.value = null;
    await load();
    refreshStaffCounts();
  } catch (e) {
    formError.value = e.message;
  } finally {
    saving.value = false;
  }
};

const askRemove = (e) => {
  formError.value = "";
  reassignTo.value = "";
  removing.value = e;
};

const remove = async () => {
  saving.value = true;
  formError.value = "";
  const e = removing.value;
  try {
    const qs = reassignTo.value ? `?reassign_to=${reassignTo.value}` : "";
    await staffApi(`/api/manager/employees/${e.id}${qs}`, { method: "DELETE" });
    removing.value = null;
    showToast(e.status === "Pending" ? "Request rejected" : `${e.name} removed`);
    await load();
    refreshStaffCounts();
  } catch (err) {
    formError.value = err.message;
  } finally {
    saving.value = false;
  }
};

onMounted(load);
</script>

<style scoped>
.sd-role {
  display: inline-flex; align-items: center; gap: 5px; white-space: nowrap;
  border: 1px solid #cfe0fb; background: #eef5ff; color: #0a5cff;
  border-radius: 999px; padding: 4px 10px; font-size: .76rem; font-weight: 700; cursor: pointer;
}
.sd-role:hover { border-color: #1ea7ff; }
.sd-role.empty { background: transparent; color: var(--ss-muted); border-style: dashed; font-weight: 600; }
.sd-role.empty:hover { color: #0a84ff; }
.sd-role-grid { display: flex; flex-wrap: wrap; gap: 8px; }
.sd-role-grid .sd-chip { padding: 7px 12px; font-size: .8rem; }
.sd-role-grid .sd-chip.on { background: #0a5cff; border-color: #0a5cff; color: #fff; }
:global(.ss-dark) .sd-role { background: rgba(30, 167, 255, .12); border-color: rgba(30, 167, 255, .3); color: #7cc4ff; }
:global(.ss-dark) .sd-role.empty { background: transparent; color: var(--ss-muted); }
</style>
