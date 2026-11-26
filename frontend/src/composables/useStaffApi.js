import { reactive } from "vue";

export const API_BASE = (process.env.VUE_APP_API_URL || "");

// Small fetch helper: returns parsed JSON, throws Error(message) on failure.
export async function staffApi(path, { method = "GET", body } = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch (e) { /* empty body */ }
  if (!res.ok) {
    const err = new Error((data && (data.message || data.error)) || `Request failed (${res.status})`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

// Live counters for the manager sidebar badges.
export const staffCounts = reactive({ pendingStaff: 0, pendingKyc: 0, openTasks: 0, pendingFunds: 0 });

export async function refreshStaffCounts() {
  try {
    const d = await staffApi("/api/staff/overview");
    staffCounts.pendingStaff = (d.employees || []).filter((e) => e.status === "Pending").length;
    staffCounts.pendingKyc = d.kyc?.pending || 0;
    staffCounts.openTasks = d.tasks?.pending || 0;
  } catch (e) { /* leave as is */ }
  // Add-money requests waiting for a Manager or Cashier
  try {
    const mid = localStorage.getItem("manager_id"), eid = localStorage.getItem("employee_id");
    const who = mid ? `role=manager&staff_id=${mid}` : eid ? `role=employee&staff_id=${eid}` : "";
    if (who) staffCounts.pendingFunds = (await staffApi(`/api/staff/fund-requests?${who}&status=Pending`)).counts?.Pending || 0;
  } catch (e) { staffCounts.pendingFunds = 0; }
}
