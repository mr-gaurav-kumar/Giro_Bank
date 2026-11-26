<template>
  <StaffShell
    portal-label="Employee Portal"
    :role-label="roleLabel"
    :user-name="employeeName"
    base-path="/employee-dashboard"
    :nav-items="navItems"
    :storage-keys="['employee_id', 'employee_name', 'employee_email', 'employee_designation']"
  />
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { LayoutDashboard, FileCheck2, MessageSquareWarning, Wallet, Users, Banknote } from "lucide-vue-next";
import { staffCounts, refreshStaffCounts } from "@/composables/useStaffApi";
import StaffShell from "@/components/StaffShell.vue";

const employeeName = localStorage.getItem("employee_name") || "Employee";
const roleLabel = ref(localStorage.getItem("employee_designation") || "Bank Employee");

// The manager can change the role at any time, so read the latest one
onMounted(async () => {
  const id = Number(localStorage.getItem("employee_id"));
  if (!id) return;
  try {
    const res = await fetch((process.env.VUE_APP_API_URL || "") + "/api/staff/overview");
    if (!res.ok) return;
    const me = ((await res.json()).employees || []).find((e) => e.id === id);
    if (!me) return;
    roleLabel.value = me.designation || "Bank Employee";
    localStorage.setItem("employee_designation", me.designation || "");
  } catch (e) { /* keep the saved label */ }
  if (isCashier.value) refreshStaffCounts();
});

// Cashiers also approve customers' add-money requests
const isCashier = computed(() => roleLabel.value.toLowerCase().includes("cashier"));
const navItems = computed(() => [
  { label: "Overview", path: "/employee-dashboard", icon: LayoutDashboard },
  { label: "Pending KYC", path: "/employee-dashboard/pending-kyc", icon: FileCheck2 },
  { label: "Customer Issues", path: "/employee-dashboard/customer-issues", icon: MessageSquareWarning },
  { label: "Customers", path: "/employee-dashboard/customers", icon: Users },
  ...(isCashier.value
    ? [{ label: "Add Money Requests", path: "/employee-dashboard/fund-requests", icon: Wallet, badge: staffCounts.pendingFunds },
       { label: "Cash Deposit", path: "/employee-dashboard/cash-deposit", icon: Banknote }]
    : []),
]);
</script>
