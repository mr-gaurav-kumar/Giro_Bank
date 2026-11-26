<template>
  <StaffShell
    portal-label="Manager Console"
    role-label="Branch Manager"
    :user-name="managerName"
    base-path="/manager-dashboard"
    :nav-items="navItems"
    :storage-keys="['manager_id', 'manager_name', 'manager_email']"
  />
</template>

<script setup>
import { computed, onMounted, watch } from "vue";
import { useRoute } from "vue-router";
import {
  LayoutDashboard, Users, UserRound, ClipboardList, PlusCircle, FileCheck2, MessageSquareWarning, Wallet, Banknote,
} from "lucide-vue-next";
import StaffShell from "@/components/StaffShell.vue";
import { staffCounts, refreshStaffCounts } from "@/composables/useStaffApi";

const managerName = localStorage.getItem("manager_name") || "Manager";
const route = useRoute();

const navItems = computed(() => [
  { label: "Overview", path: "/manager-dashboard", icon: LayoutDashboard },
  { label: "Employees", path: "/manager-dashboard/employees", icon: Users, badge: staffCounts.pendingStaff },
  { label: "Customers", path: "/manager-dashboard/customers", icon: UserRound },
  { label: "KYC Approvals", path: "/manager-dashboard/pending-kyc", icon: FileCheck2, badge: staffCounts.pendingKyc },
  { label: "Add Money Requests", path: "/manager-dashboard/fund-requests", icon: Wallet, badge: staffCounts.pendingFunds },
  { label: "Cash Deposit", path: "/manager-dashboard/cash-deposit", icon: Banknote },
  { label: "Tasks", path: "/manager-dashboard/active-tasks", icon: ClipboardList },
  { label: "Assign Task", path: "/manager-dashboard/create-task", icon: PlusCircle },
  { label: "Customer Issues", path: "/manager-dashboard/customer-issues", icon: MessageSquareWarning },
]);

onMounted(refreshStaffCounts);
watch(() => route.path, refreshStaffCounts);
</script>
