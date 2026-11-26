import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Login from '../components/Login.vue'
import Register from '../components/Register.vue'
import VerifyOtp from '../components/VerifyOTP.vue'
import ForgotPassword from '../components/ForgotPassword.vue'
import ResetPassword from '../components/ResetPassword.vue'
import Dashboard from '../components/Dashboard.vue'
import KYCUpload from "../components/KYCUpload.vue";
import Beneficiary from '../components/Beneficiary.vue'
import KYCOTP from '@/components/KYCOTP.vue'
import AIAssistent from '@/components/AIAssistent.vue'
import ManagerDashboardLayout from '@/components/ManagerDashboardLayout.vue'
import ManagerDashboardHome from '@/components/ManagerDashboardHome.vue'
import ManagerActiveTasks from '@/components/ManagerActiveTasks.vue'
import ManagerCreateTask from '@/components/ManagerCreateTask.vue'
import ManagerEmployees from '@/components/ManagerEmployees.vue'
import ManagerCustomers from '@/components/ManagerCustomers.vue'
import EmployeeDashboard from '@/components/EmployeeDashboard.vue'
import EmployeeDashboardHome from '@/components/EmployeeDashboardHome.vue'
import PendingKYC from '@/components/PendingKYC.vue'
import CustomerIssues from '@/components/CustomerIssues.vue'
import Payments from '@/components/Payments.vue'
import Profile from '@/components/Profile.vue'
import TransactionConfirm from '@/components/TransactionConfirm.vue'
import TransactionConfirmBill from '@/components/TransactionConfirmBill.vue'
import CustomerDisputes from '@/components/CustomerDisputes.vue'
import FundRequests from '@/components/FundRequests.vue'
import CashDeposit from '@/components/CashDeposit.vue'
import { getToken, getRole, clearLogin } from '@/services/auth'

const routes = [
  // Customer routes (flat structure - preserved)
  { path: '/', name: 'home', component: Home },
  { path: "/login", name: 'login', component: Login },
  { path: "/register", name: 'register', component: Register },
  // Staff (employee + manager) get their own login / register pages
  { path: "/staff/login", name: 'staff-login', component: Login },
  { path: "/staff/register", name: 'staff-register', component: Register },
  { path: "/verify", name: 'VerifyOtp', component: VerifyOtp },
  { path: "/forgot", name: 'ForgotPassword', component: ForgotPassword },
  { path: "/reset", name: 'ResetPassword', component: ResetPassword },
  { path: "/dashboard", name: 'Dashboard', component: Dashboard },
  { path: "/transfer", name: 'Transfer', component: Dashboard },
  { path: "/beneficiary", name: 'Beneficiary', component: Beneficiary },
  { path: "/history", name: 'History', component: Dashboard },
  { path: "/kyc-upload/:customer_id", component: KYCUpload },
  { path: "/kyc-otp/:customer_id", component: KYCOTP },
  { path: "/chatbot", component: AIAssistent},
  { path: "/payments", name: "Payments", component: Payments },
  { path: "/profile", name: "Profile", component: Profile },
  { path: "/disputes", name: "CustomerDisputes", component: CustomerDisputes },
  { path: "/transaction-confirm", name: "TransactionConfirm", component: TransactionConfirm },
  { path: "/transaction-confirm-bill", name: "TransactionConfirmBill", component: TransactionConfirmBill },
  
  // Manager routes (nested structure)
  // Old KYC panel address: open the new manager KYC page instead
  { path: "/manager", redirect: "/manager-dashboard/pending-kyc" },
  {
    path: "/manager-dashboard",
    component: ManagerDashboardLayout,
    children: [
      { path: '', component: ManagerDashboardHome },
      { path: 'active-tasks', component: ManagerActiveTasks },
      { path: 'create-task', component: ManagerCreateTask },
      { path: 'employees', component: ManagerEmployees },
      { path: 'customers', component: ManagerCustomers },
      { path: 'pending-kyc', component: PendingKYC },
      { path: 'customer-issues', component: CustomerIssues },
      { path: 'fund-requests', component: FundRequests },
      { path: 'cash-deposit', component: CashDeposit }
    ]
  },
  
  // Employee routes (nested structure)
  {
    path: "/employee-dashboard",
    component: EmployeeDashboard,
    children: [
      { path: '', component: EmployeeDashboardHome },
      { path: 'pending-kyc', component: PendingKYC },
      { path: 'customer-issues', component: CustomerIssues },
      { path: 'fund-requests', component: FundRequests },
      { path: 'cash-deposit', component: CashDeposit },
      { path: 'customers', component: ManagerCustomers }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(process.env.BASE_URL),
  routes
})

// Who may open which page. The backend checks every call too; this just
// sends people to the right login page instead of showing empty screens.
const CUSTOMER_PAGES = ["/dashboard", "/transfer", "/history", "/beneficiary", "/payments", "/chatbot",
  "/disputes", "/profile", "/transaction-confirm", "/transaction-confirm-bill"];
const LOGIN_PAGES = ["/login", "/register", "/staff/login"];

function neededRole(path) {
  if (path.startsWith("/manager-dashboard")) return "manager";
  if (path.startsWith("/employee-dashboard")) return "employee";
  if (CUSTOMER_PAGES.includes(path.replace(/\/+$/, ""))) return "customer";
  return null;
}

router.beforeEach((to, from, next) => {
  document.title = 'GIROBANK';
  // Opening a login / register page signs out the old session
  if (LOGIN_PAGES.includes(to.path)) clearLogin();
  const need = neededRole(to.path);
  if (!need) return next();
  if (getToken() && getRole() === need) return next();
  if (need === "customer") return next({ path: "/login", query: { next: to.fullPath } });
  return next({ path: "/staff/login", query: { next: to.fullPath } });
})

export default router
