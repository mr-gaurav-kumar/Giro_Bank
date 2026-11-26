<template>
  <div class="sd-page">
    <div class="sd-pagehead">
      <div>
        <h1>Tasks</h1>
        <p>See every task, move work between employees and change priorities.</p>
      </div>
      <router-link to="/manager-dashboard/create-task" class="sd-btn sd-btn-primary"><PlusCircle :size="16" /> Assign task</router-link>
    </div>

    <div class="sd-mini-kpis">
      <div v-for="t in tabs" :key="t.key" class="sd-mini" :class="[t.tone, { on: tab === t.key }]" @click="tab = t.key">
        <span class="sd-kpi-icon"><component :is="t.icon" :size="17" /></span>
        <div><b>{{ t.count }}</b><span>{{ t.label }}</span></div>
      </div>
    </div>

    <section class="sd-panel">
      <div class="sd-toolbar">
        <div class="sd-search">
          <Search :size="15" />
          <input v-model="q" type="text" placeholder="Search task, customer or employee" />
        </div>
        <div class="d-flex gap-2 align-items-center">
          <select v-model="empFilter" class="sd-select-inline">
            <option value="">All employees</option>
            <option v-for="e in employees" :key="e.id" :value="e.id">{{ e.name }}{{ e.designation ? " · " + e.designation : "" }}</option>
          </select>
          <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load"><RefreshCw :size="14" /> Refresh</button>
        </div>
      </div>

      <template v-if="loading"><div class="sd-skel" v-for="n in 3" :key="n"></div></template>
      <div v-else-if="error" class="sd-error"><AlertTriangle :size="18" /><span>{{ error }}</span>
        <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load">Retry</button></div>
      <div v-else-if="!filtered.length" class="sd-empty">
        <div class="sd-empty-icon"><ClipboardList :size="26" /></div>
        <h4>No tasks here</h4>
        <p>{{ tasks.length ? 'Try another filter.' : 'Assign the first task to your team.' }}</p>
      </div>
      <div v-else class="table-responsive">
        <table class="sd-table">
          <thead>
            <tr><th>Task</th><th>Customer</th><th>Assigned to</th><th>Priority</th><th>Due</th><th>Status</th><th class="num">Actions</th></tr>
          </thead>
          <tbody>
            <tr v-for="t in filtered" :key="t.id">
              <td style="max-width: 280px;">
                <strong :style="isDone(t) ? 'text-decoration: line-through; color: var(--ss-muted)' : ''">{{ t.name }}</strong>
                <div v-if="t.description" style="color: var(--ss-muted); font-size: .8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{{ t.description }}</div>
              </td>
              <td>{{ t.customer }}</td>
              <td>
                <select class="sd-select-inline" :value="t.employee_id" :disabled="busy === t.id || isDone(t)" @change="update(t, { employee_id: +$event.target.value }, 'Task reassigned')">
                  <option v-for="e in assignable(t)" :key="e.id" :value="e.id">{{ e.name }}{{ e.designation ? " · " + e.designation : "" }}</option>
                </select>
              </td>
              <td>
                <select class="sd-select-inline" :value="t.priority" :disabled="busy === t.id || isDone(t)" @change="update(t, { priority: $event.target.value }, 'Priority updated')">
                  <option>High</option><option>Medium</option><option>Low</option>
                </select>
              </td>
              <td :style="isOverdue(t) ? 'color:#dc2626;font-weight:700' : ''">{{ fmt(t.due_date) }}</td>
              <td>
                <span v-if="isDone(t)" class="sd-status st-active">Done</span>
                <span v-else-if="isOverdue(t)" class="sd-status st-blocked">Overdue</span>
                <span v-else class="sd-status st-review">Open</span>
              </td>
              <td>
                <div class="sd-actions">
                  <button v-if="!isDone(t)" type="button" class="sd-act good" :disabled="busy === t.id" @click="update(t, { status: 'complete' }, 'Marked as done')"><Check :size="14" /> Done</button>
                  <button v-else type="button" class="sd-act" :disabled="busy === t.id" @click="update(t, { status: 'Pending' }, 'Task reopened')"><RotateCcw :size="14" /> Reopen</button>
                  <button type="button" class="sd-icon-btn danger" title="Delete task" @click="removing = t"><Trash2 :size="15" /></button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div v-if="removing" class="sd-modal-back" @click.self="removing = null">
      <div class="sd-modal">
        <div class="sd-modal-head"><h3>Delete task?</h3><button type="button" class="sd-icon-btn" @click="removing = null"><X :size="16" /></button></div>
        <div class="sd-modal-body"><p class="mb-0">"<strong>{{ removing.name }}</strong>" will be removed for {{ removing.employee }}.</p></div>
        <div class="sd-modal-foot">
          <button type="button" class="sd-btn sd-btn-soft" @click="removing = null">Cancel</button>
          <button type="button" class="sd-btn sd-btn-danger" @click="remove">Delete</button>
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
  PlusCircle, Search, RefreshCw, AlertTriangle, ClipboardList, Check, RotateCcw, Trash2, X, CheckCircle2,
  Clock, Flame, ListChecks,
} from "lucide-vue-next";
import { staffApi, refreshStaffCounts } from "@/composables/useStaffApi";

const tasks = ref([]);
const employees = ref([]);
const loading = ref(true);
const error = ref("");
const tab = ref("open");
const q = ref("");
const empFilter = ref("");
const busy = ref(null);
const removing = ref(null);
const toast = ref(null);

const isDone = (t) => ["complete", "completed"].includes((t.status || "").toLowerCase());
const isOverdue = (t) => !isDone(t) && t.due_date && new Date(t.due_date) < new Date(new Date().toDateString());

const tabs = computed(() => [
  { key: "open", label: "Open", count: tasks.value.filter((t) => !isDone(t)).length, icon: Clock, tone: "tone-blue" },
  { key: "overdue", label: "Overdue", count: tasks.value.filter(isOverdue).length, icon: Flame, tone: "tone-red" },
  { key: "done", label: "Completed", count: tasks.value.filter(isDone).length, icon: CheckCircle2, tone: "tone-green" },
  { key: "all", label: "All tasks", count: tasks.value.length, icon: ListChecks, tone: "tone-violet" },
]);

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase();
  return tasks.value.filter((t) => {
    if (tab.value === "open" && isDone(t)) return false;
    if (tab.value === "done" && !isDone(t)) return false;
    if (tab.value === "overdue" && !isOverdue(t)) return false;
    if (empFilter.value && t.employee_id !== empFilter.value) return false;
    return !s || [t.name, t.customer, t.employee].some((v) => (v || "").toLowerCase().includes(s));
  });
});

// Active employees, plus whoever currently holds the task (so the select shows them)
const assignable = (t) => employees.value.filter((e) => e.status === "Active" || e.id === t.employee_id);

const fmt = (d) => (d ? new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "—");
const showToast = (text, isError = false) => {
  toast.value = { text, error: isError };
  setTimeout(() => (toast.value = null), 2600);
};

const load = async () => {
  loading.value = true;
  error.value = "";
  try {
    const [t, e] = await Promise.all([staffApi("/api/task/get"), staffApi("/api/manager/employees")]);
    tasks.value = Array.isArray(t) ? t : [];
    employees.value = e;
  } catch (err) {
    error.value = "Couldn't load tasks. Is the backend running on port 5000?";
  } finally {
    loading.value = false;
  }
};

const update = async (t, body, msg) => {
  busy.value = t.id;
  try {
    await staffApi(`/api/manager/tasks/${t.id}`, { method: "PUT", body });
    if (body.employee_id) {
      t.employee_id = body.employee_id;
      t.employee = employees.value.find((e) => e.id === body.employee_id)?.name || t.employee;
    }
    if (body.priority) t.priority = body.priority;
    if (body.status) t.status = body.status;
    showToast(msg);
    refreshStaffCounts();
  } catch (e) {
    showToast(e.message, true);
  } finally {
    busy.value = null;
  }
};

const remove = async () => {
  const t = removing.value;
  try {
    await staffApi(`/api/manager/tasks/${t.id}`, { method: "DELETE" });
    tasks.value = tasks.value.filter((x) => x.id !== t.id);
    showToast("Task deleted");
    refreshStaffCounts();
  } catch (e) {
    showToast(e.message, true);
  } finally {
    removing.value = null;
  }
};

onMounted(load);
</script>
