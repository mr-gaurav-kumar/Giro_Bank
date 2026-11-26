<template>
  <div class="sd-page">
    <!-- Welcome -->
    <section class="sd-hero">
      <div class="sd-hero-row">
        <div>
          <p class="sd-eyebrow">Branch overview</p>
          <h1>{{ greeting }}, {{ firstName }}</h1>
          <p class="sd-sub">
            <strong class="text-white">{{ data.kyc.pending }}</strong> KYC
            {{ data.kyc.pending === 1 ? 'request is' : 'requests are' }} waiting for approval and
            <strong class="text-white">{{ data.tasks.pending }}</strong> team
            {{ data.tasks.pending === 1 ? 'task is' : 'tasks are' }} open.
          </p>
        </div>
        <div class="sd-hero-actions">
          <router-link to="/manager-dashboard/pending-kyc" class="sd-btn sd-btn-primary">
            <FileCheck2 :size="16" /> Approve KYC
          </router-link>
          <router-link to="/manager-dashboard/create-task" class="sd-btn sd-btn-glass">
            <PlusCircle :size="16" /> Assign task
          </router-link>
        </div>
      </div>
    </section>

    <div v-if="error" class="sd-error" style="margin: 0 0 20px;">
      <AlertTriangle :size="18" />
      <span>Couldn't load live numbers. Is the backend running on port 5000?</span>
      <button type="button" class="sd-btn sd-btn-soft sd-btn-sm" @click="load">Retry</button>
    </div>

    <div v-if="pendingStaff" class="sd-callout">
      <UserPlus :size="18" />
      {{ pendingStaff }} new {{ pendingStaff === 1 ? 'employee is' : 'employees are' }} waiting for your approval.
      <router-link to="/manager-dashboard/employees" class="sd-btn sd-btn-soft sd-btn-sm">Review staff</router-link>
    </div>

    <!-- KPIs -->
    <section class="sd-kpis">
      <div class="sd-kpi tone-violet">
        <div class="sd-kpi-top"><span class="sd-kpi-label">Team members</span><span class="sd-kpi-icon"><Users :size="18" /></span></div>
        <div class="sd-kpi-value">{{ data.employees.length - pendingStaff }}</div>
        <div class="sd-kpi-foot">{{ pendingStaff ? pendingStaff + ' waiting for approval' : 'Employees on the team' }}</div>
      </div>
      <div class="sd-kpi tone-blue">
        <div class="sd-kpi-top"><span class="sd-kpi-label">KYC pending</span><span class="sd-kpi-icon"><FileCheck2 :size="18" /></span></div>
        <div class="sd-kpi-value">{{ data.kyc.pending }}</div>
        <div class="sd-kpi-foot">{{ data.kyc.approved }} approved so far</div>
      </div>
      <div class="sd-kpi tone-amber">
        <div class="sd-kpi-top"><span class="sd-kpi-label">Open tasks</span><span class="sd-kpi-icon"><Clock :size="18" /></span></div>
        <div class="sd-kpi-value">{{ data.tasks.pending }}</div>
        <div class="sd-kpi-foot">{{ data.tasks.overdue }} overdue &middot; {{ data.tasks.high_priority }} high priority</div>
      </div>
      <div class="sd-kpi tone-green">
        <div class="sd-kpi-top"><span class="sd-kpi-label">Accounts</span><span class="sd-kpi-icon"><Landmark :size="18" /></span></div>
        <div class="sd-kpi-value">{{ data.accounts }}</div>
        <div class="sd-kpi-foot">{{ data.customers.length }} registered customers</div>
      </div>
    </section>

    <!-- Charts -->
    <div class="sd-grid">
      <section class="sd-panel">
        <div class="sd-panel-head">
          <div>
            <h3 class="sd-panel-title">Team workload</h3>
            <p class="sd-panel-sub">Completed vs open tasks for each employee</p>
          </div>
        </div>
        <div class="sd-panel-body">
          <div v-show="team.length" class="sd-chart"><canvas ref="workloadCanvas"></canvas></div>
          <div v-if="!team.length" class="sd-empty">
            <div class="sd-empty-icon"><Users :size="26" /></div>
            <h4>No employees yet</h4>
            <p>Add staff from the Employees page, or approve those who sign up via Staff Onboarding.</p>
          </div>
        </div>
      </section>

      <section class="sd-panel">
        <div class="sd-panel-head">
          <div>
            <h3 class="sd-panel-title">KYC status</h3>
            <p class="sd-panel-sub">All customer submissions</p>
          </div>
        </div>
        <div class="sd-panel-body">
          <div v-show="kycTotal" class="sd-chart"><canvas ref="kycCanvas"></canvas></div>
          <div v-if="!kycTotal" class="sd-empty">
            <div class="sd-empty-icon"><FileCheck2 :size="26" /></div>
            <h4>No KYC submissions</h4>
            <p>New customer documents will appear here.</p>
          </div>
        </div>
      </section>
    </div>

    <div class="sd-grid">
      <!-- Team table -->
      <section class="sd-panel">
        <div class="sd-panel-head">
          <div>
            <h3 class="sd-panel-title">Team performance</h3>
            <p class="sd-panel-sub">Live from assigned tasks</p>
          </div>
          <router-link to="/manager-dashboard/active-tasks" class="sd-btn sd-btn-soft sd-btn-sm">View all tasks</router-link>
        </div>
        <div v-if="!team.length" class="sd-empty">
          <div class="sd-empty-icon"><Users :size="26" /></div>
          <h4>Your team is empty</h4>
          <p>Once employees join, their progress shows here.</p>
        </div>
        <div v-else class="table-responsive">
          <table class="sd-table">
            <thead><tr><th>Employee</th><th>Open</th><th>Done</th><th style="width: 30%;">Completion</th></tr></thead>
            <tbody>
              <tr v-for="e in team" :key="e.id">
                <td>
                  <div class="sd-person">
                    <span class="sd-person-av">{{ initials(e.name) }}</span>
                    <div><strong>{{ e.name }}</strong><small>{{ e.email }}</small></div>
                  </div>
                </td>
                <td>{{ e.pending }}</td>
                <td>{{ e.completed }}</td>
                <td>
                  <div class="d-flex align-items-center gap-2">
                    <div class="sd-bar flex-grow-1"><span :style="{ width: pct(e) + '%' }"></span></div>
                    <small style="color: var(--ss-muted); font-weight: 700; min-width: 36px;">{{ pct(e) }}%</small>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Quick actions -->
      <section class="sd-panel">
        <div class="sd-panel-head"><h3 class="sd-panel-title">Quick actions</h3></div>
        <router-link to="/manager-dashboard/employees" class="sd-link">
          <span class="sd-link-icon" style="background: rgba(16,185,129,.13); color: #059669;"><UserPlus :size="18" /></span>
          <span class="sd-link-text"><strong>Staff onboarding</strong><small>Approve, block or add employees</small></span>
          <span class="sd-badge">{{ pendingStaff }}</span>
        </router-link>
        <router-link to="/manager-dashboard/customers" class="sd-link">
          <span class="sd-link-icon" style="background: rgba(10,92,255,.1); color: #0a5cff;"><UserRound :size="18" /></span>
          <span class="sd-link-text"><strong>Customers</strong><small>Block, unblock or remove accounts</small></span>
          <ChevronRight :size="16" style="color: var(--ss-muted);" />
        </router-link>
        <router-link to="/manager-dashboard/pending-kyc" class="sd-link">
          <span class="sd-link-icon" style="background: rgba(30,167,255,.12); color: #0a84ff;"><FileCheck2 :size="18" /></span>
          <span class="sd-link-text"><strong>KYC approvals</strong><small>Approve or reject documents</small></span>
          <span class="sd-badge">{{ data.kyc.pending }}</span>
        </router-link>
        <router-link to="/manager-dashboard/create-task" class="sd-link">
          <span class="sd-link-icon" style="background: rgba(99,102,241,.13); color: #4f46e5;"><PlusCircle :size="18" /></span>
          <span class="sd-link-text"><strong>Assign a task</strong><small>Give work to an employee</small></span>
          <ChevronRight :size="16" style="color: var(--ss-muted);" />
        </router-link>
        <router-link to="/manager-dashboard/active-tasks" class="sd-link">
          <span class="sd-link-icon" style="background: rgba(245,158,11,.13); color: #d97706;"><ClipboardList :size="18" /></span>
          <span class="sd-link-text"><strong>Active tasks</strong><small>Track what the team is doing</small></span>
          <span class="sd-badge">{{ data.tasks.pending }}</span>
        </router-link>
        <router-link to="/manager-dashboard/customer-issues" class="sd-link">
          <span class="sd-link-icon" style="background: rgba(239,68,68,.12); color: #dc2626;"><MessageSquareWarning :size="18" /></span>
          <span class="sd-link-text"><strong>Customer issues</strong><small>Open complaints and disputes</small></span>
          <span class="sd-badge">{{ data.issues.open }}</span>
        </router-link>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from "vue";
import { Chart, registerables } from "chart.js";
import {
  Users, FileCheck2, Clock, Landmark, PlusCircle, ClipboardList, MessageSquareWarning,
  AlertTriangle, ChevronRight, UserPlus, UserRound,
} from "lucide-vue-next";

Chart.register(...registerables);

const BASE = (process.env.VUE_APP_API_URL || "");
const managerName = localStorage.getItem("manager_name") || "Manager";
const firstName = managerName.split(" ")[0];
const greeting = (() => {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
})();

const data = ref({
  employees: [], customers: [], accounts: 0,
  tasks: { total: 0, completed: 0, pending: 0, high_priority: 0, overdue: 0 },
  issues: { total: 0, open: 0 },
  kyc: { pending: 0, approved: 0, rejected: 0 },
});
const error = ref(false);
const workloadCanvas = ref(null);
const kycCanvas = ref(null);
let charts = [];

const team = computed(() => data.value.employees.filter((e) => e.status !== "Pending"));
const pendingStaff = computed(() => data.value.employees.filter((e) => e.status === "Pending").length);
const kycTotal = computed(() => data.value.kyc.pending + data.value.kyc.approved + data.value.kyc.rejected);
const initials = (n) => (n || "?").split(" ").filter(Boolean).map((x) => x[0]).join("").toUpperCase().slice(0, 2);
const pct = (e) => (e.total ? Math.round((e.completed / e.total) * 100) : 0);

const isDark = () => document.documentElement.getAttribute("data-theme") === "dark";

const drawCharts = () => {
  charts.forEach((c) => c.destroy());
  charts = [];
  const grid = isDark() ? "rgba(255,255,255,.08)" : "rgba(11,31,58,.06)";
  const tick = isDark() ? "#8ea0bd" : "#64748b";
  const font = { family: "'Plus Jakarta Sans', sans-serif", size: 12, weight: "600" };

  if (workloadCanvas.value && team.value.length) {
    charts.push(new Chart(workloadCanvas.value, {
      type: "bar",
      data: {
        labels: team.value.map((e) => e.name),
        datasets: [
          { label: "Completed", data: team.value.map((e) => e.completed), backgroundColor: "#1ea7ff", borderRadius: 6, maxBarThickness: 38 },
          { label: "Open", data: team.value.map((e) => e.pending), backgroundColor: "#0b1f3a", borderRadius: 6, maxBarThickness: 38 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { usePointStyle: true, color: tick, font } } },
        scales: {
          x: { stacked: true, grid: { display: false }, ticks: { color: tick, font } },
          y: { stacked: true, beginAtZero: true, grid: { color: grid }, ticks: { color: tick, font, precision: 0 } },
        },
      },
    }));
  }

  if (kycCanvas.value && kycTotal.value) {
    charts.push(new Chart(kycCanvas.value, {
      type: "doughnut",
      data: {
        labels: ["Approved", "Pending", "Rejected"],
        datasets: [{
          data: [data.value.kyc.approved, data.value.kyc.pending, data.value.kyc.rejected],
          backgroundColor: ["#10b981", "#1ea7ff", "#ef4444"],
          borderWidth: 0, hoverOffset: 6,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: "68%",
        plugins: { legend: { position: "bottom", labels: { usePointStyle: true, color: tick, font, padding: 14 } } },
      },
    }));
  }
};

const load = async () => {
  error.value = false;
  try {
    const res = await fetch(`${BASE}/api/staff/overview`);
    if (!res.ok) throw new Error();
    data.value = await res.json();
  } catch (e) {
    error.value = true;
  }
  await nextTick();
  drawCharts();
};

onMounted(load);
onBeforeUnmount(() => charts.forEach((c) => c.destroy()));
</script>
