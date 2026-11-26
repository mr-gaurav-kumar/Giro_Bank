<template>
  <div class="sd-page">
    <!-- Welcome -->
    <section class="sd-hero">
      <div class="sd-hero-row">
        <div>
          <p class="sd-eyebrow">{{ greeting }}</p>
          <h1>Welcome back, {{ firstName }}</h1>
          <p class="sd-sub">
            You have <strong class="text-white">{{ pendingCount }}</strong> open
            {{ pendingCount === 1 ? 'task' : 'tasks' }}<span v-if="overdueCount">, {{ overdueCount }} past due</span>.
            Keep customer requests moving today.
          </p>
        </div>
        <div class="sd-hero-actions">
          <router-link to="/employee-dashboard/pending-kyc" class="sd-btn sd-btn-primary">
            <FileCheck2 :size="16" /> Review KYC
          </router-link>
          <router-link to="/employee-dashboard/customer-issues" class="sd-btn sd-btn-glass">
            <MessageSquareWarning :size="16" /> Customer issues
          </router-link>
        </div>
      </div>
    </section>

    <!-- KPIs -->
    <section class="sd-kpis">
      <div class="sd-kpi tone-amber">
        <div class="sd-kpi-top"><span class="sd-kpi-label">Open tasks</span><span class="sd-kpi-icon"><Clock :size="18" /></span></div>
        <div class="sd-kpi-value">{{ pendingCount }}</div>
        <div class="sd-kpi-foot">{{ overdueCount }} past due date</div>
      </div>
      <div class="sd-kpi tone-green">
        <div class="sd-kpi-top"><span class="sd-kpi-label">Completed</span><span class="sd-kpi-icon"><CheckCircle2 :size="18" /></span></div>
        <div class="sd-kpi-value">{{ completedCount }}</div>
        <div class="sd-kpi-foot">{{ completionRate }}% completion rate</div>
      </div>
      <div class="sd-kpi tone-red">
        <div class="sd-kpi-top"><span class="sd-kpi-label">High priority</span><span class="sd-kpi-icon"><Flame :size="18" /></span></div>
        <div class="sd-kpi-value">{{ highCount }}</div>
        <div class="sd-kpi-foot">Open and marked high</div>
      </div>
      <div class="sd-kpi tone-blue">
        <div class="sd-kpi-top"><span class="sd-kpi-label">KYC in queue</span><span class="sd-kpi-icon"><FileCheck2 :size="18" /></span></div>
        <div class="sd-kpi-value">{{ overview.kyc.pending }}</div>
        <div class="sd-kpi-foot">Waiting for verification</div>
      </div>
    </section>

    <div class="sd-grid">
      <!-- Tasks -->
      <section class="sd-panel">
        <div class="sd-panel-head">
          <div>
            <h3 class="sd-panel-title">My tasks</h3>
            <p class="sd-panel-sub">Assigned to you by your manager</p>
          </div>
          <div class="sd-seg">
            <button v-for="f in filters" :key="f.key" type="button" :class="{ active: filter === f.key }" @click="filter = f.key">
              {{ f.label }}<span class="count">{{ f.count }}</span>
            </button>
          </div>
        </div>

        <template v-if="loading">
          <div class="sd-skel" v-for="n in 3" :key="n"></div>
        </template>

        <div v-else-if="error" class="sd-error">
          <AlertTriangle :size="18" />
          <span>Couldn't load your tasks. Is the backend running on port 5000?</span>
          <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="loadAll">Retry</button>
        </div>

        <div v-else-if="visibleTasks.length === 0" class="sd-empty">
          <div class="sd-empty-icon"><ClipboardCheck :size="26" /></div>
          <h4>{{ tasks.length === 0 ? 'No tasks assigned yet' : 'Nothing here' }}</h4>
          <p>{{ tasks.length === 0 ? 'New work from your manager will show up here.' : 'No tasks match this filter.' }}</p>
        </div>

        <div v-else>
          <div v-for="task in visibleTasks" :key="task.id" class="sd-task" :class="{ done: isDone(task) }">
            <span class="sd-task-mark" :style="{ background: markColor(task) }"></span>
            <div class="sd-task-main">
              <p class="sd-task-title">{{ task.name }}</p>
              <p v-if="task.description" class="sd-task-desc">{{ task.description }}</p>
              <div class="sd-meta">
                <span><User :size="13" /> {{ task.customer }}</span>
                <span><CalendarDays :size="13" /> Due {{ formatDate(task.due_date) }}</span>
                <span>#{{ task.id }}</span>
              </div>
            </div>
            <div class="sd-task-side">
              <div class="d-flex gap-1">
                <span :class="['sd-pill', 'pill-' + (task.priority || 'low').toLowerCase()]">{{ task.priority }}</span>
                <span v-if="isDone(task)" class="sd-pill pill-done">Done</span>
                <span v-else-if="isOverdue(task)" class="sd-pill pill-overdue">Overdue</span>
              </div>
              <button v-if="!isDone(task)" type="button" class="sd-btn sd-btn-success sd-btn-sm" :disabled="busyId === task.id" @click="complete(task)">
                <Check :size="14" /> {{ busyId === task.id ? 'Saving…' : 'Mark complete' }}
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- Right column -->
      <div>
        <section class="sd-panel">
          <div class="sd-panel-head"><h3 class="sd-panel-title">Your progress</h3></div>
          <div class="sd-panel-body text-center">
            <div class="sd-ring" :style="{ '--p': completionRate }">
              <div><div><strong>{{ completionRate }}%</strong><small>Complete</small></div></div>
            </div>
            <p class="mb-0" style="color: var(--ss-muted); font-size: .86rem;">
              {{ completedCount }} of {{ tasks.length }} tasks done
            </p>
          </div>
        </section>

        <section class="sd-panel">
          <div class="sd-panel-head"><h3 class="sd-panel-title">Work queues</h3></div>
          <router-link to="/employee-dashboard/pending-kyc" class="sd-link">
            <span class="sd-link-icon" style="background: rgba(30,167,255,.12); color: #0a84ff;"><FileCheck2 :size="18" /></span>
            <span class="sd-link-text"><strong>KYC verification</strong><small>Check documents with AI help</small></span>
            <span class="sd-badge">{{ overview.kyc.pending }}</span>
          </router-link>
          <router-link to="/employee-dashboard/customer-issues" class="sd-link">
            <span class="sd-link-icon" style="background: rgba(245,158,11,.13); color: #d97706;"><MessageSquareWarning :size="18" /></span>
            <span class="sd-link-text"><strong>Customer issues</strong><small>Disputes and complaints</small></span>
            <span class="sd-badge">{{ overview.issues.open }}</span>
          </router-link>
        </section>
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
  Clock, CheckCircle2, Flame, FileCheck2, MessageSquareWarning, AlertTriangle,
  ClipboardCheck, User, CalendarDays, Check,
} from "lucide-vue-next";

const BASE = (process.env.VUE_APP_API_URL || "");
const employeeId = localStorage.getItem("employee_id");
const employeeName = localStorage.getItem("employee_name") || "Employee";

const tasks = ref([]);
const overview = ref({ kyc: { pending: 0 }, issues: { open: 0 } });
const loading = ref(true);
const error = ref(false);
const filter = ref("open");
const busyId = ref(null);
const toast = ref(null);

const firstName = employeeName.split(" ")[0];
const greeting = (() => {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
})();

const isDone = (t) => ["complete", "completed"].includes((t.status || "").toLowerCase());
const isOverdue = (t) => !isDone(t) && t.due_date && new Date(t.due_date) < new Date(new Date().toDateString());

const pendingCount = computed(() => tasks.value.filter((t) => !isDone(t)).length);
const completedCount = computed(() => tasks.value.filter(isDone).length);
const overdueCount = computed(() => tasks.value.filter(isOverdue).length);
const highCount = computed(() => tasks.value.filter((t) => !isDone(t) && (t.priority || "").toLowerCase() === "high").length);
const completionRate = computed(() => (tasks.value.length ? Math.round((completedCount.value / tasks.value.length) * 100) : 0));

const filters = computed(() => [
  { key: "open", label: "Open", count: pendingCount.value },
  { key: "done", label: "Done", count: completedCount.value },
  { key: "all", label: "All", count: tasks.value.length },
]);

const prioRank = { high: 0, medium: 1, low: 2 };
const visibleTasks = computed(() => {
  let list = tasks.value;
  if (filter.value === "open") list = list.filter((t) => !isDone(t));
  if (filter.value === "done") list = list.filter(isDone);
  return [...list].sort(
    (a, b) =>
      Number(isDone(a)) - Number(isDone(b)) ||
      (prioRank[(a.priority || "").toLowerCase()] ?? 3) - (prioRank[(b.priority || "").toLowerCase()] ?? 3) ||
      new Date(a.due_date) - new Date(b.due_date)
  );
});

const markColor = (t) => {
  if (isDone(t)) return "#10b981";
  const p = (t.priority || "").toLowerCase();
  return p === "high" ? "#ef4444" : p === "medium" ? "#f59e0b" : "#1ea7ff";
};

const formatDate = (d) =>
  d ? new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "N/A";

const showToast = (text, isError = false) => {
  toast.value = { text, error: isError };
  setTimeout(() => (toast.value = null), 2600);
};

const loadAll = async () => {
  loading.value = true;
  error.value = false;
  try {
    const q = employeeId ? `?employee_id=${employeeId}` : "";
    const res = await fetch(`${BASE}/api/task/get${q}`);
    if (!res.ok) throw new Error("tasks");
    const data = await res.json();
    tasks.value = Array.isArray(data) ? data : [];
  } catch (e) {
    error.value = true;
  } finally {
    loading.value = false;
  }
  try {
    const res = await fetch(`${BASE}/api/staff/overview`);
    if (res.ok) overview.value = await res.json();
  } catch (e) {
    /* counters stay at 0 */
  }
};

const complete = async (task) => {
  busyId.value = task.id;
  try {
    const res = await fetch(`${BASE}/api/task/update/${task.id}`, { method: "PUT" });
    if (!res.ok) throw new Error();
    task.status = "complete";
    showToast("Task marked as complete");
  } catch (e) {
    showToast("Could not update the task", true);
  } finally {
    busyId.value = null;
  }
};

onMounted(loadAll);
</script>
