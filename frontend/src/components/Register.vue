<template>
  <div class="gb-auth-split font-sans">
    <!-- Brand panel -->
    <aside class="gb-auth-brand">
      <div class="gb-auth-brand-glow"></div>
      <router-link to="/" class="d-inline-block position-relative">
        <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="gb-auth-brand-logo" />
      </router-link>
      <div class="gb-auth-brand-copy">
        <h2>{{ isStaff ? 'Welcome to the GIRO Bank team.' : 'Open your account in minutes.' }}</h2>
        <p>{{ isStaff ? 'Set up your staff profile to review KYC, resolve customer issues and manage tasks.' : 'Fully digital KYC, OTP-secured logins and a ₹10,000 welcome balance once you are approved.' }}</p>
        <img :src="require('@/assets/brand/banner-hero.jpg')" alt="GIRO Bank" class="gb-auth-brand-img" />
        <ul class="gb-auth-points">
          <li>OTP protected logins</li>
          <li>Instant transfers and bill payments</li>
          <li>AI-powered spending insights</li>
        </ul>
      </div>
      <small class="gb-auth-brand-foot">© GIRO Bank · gauravkr.pro@gmail.com</small>
    </aside>

    <!-- Form panel -->
    <main class="gb-auth-main">
      <div class="gb-auth-card">
        <div class="d-flex justify-content-between align-items-center mb-4">
          <router-link to="/" class="gb-back-home mb-0">← Back to home</router-link>
          <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="gb-auth-mobile-logo" />
        </div>
        <span class="gb-auth-kicker">{{ isStaff ? 'Staff portal' : 'Get started' }}</span>
        <h1 class="gb-auth-title">{{ isStaff ? 'Staff Onboarding' : 'Open your account' }}</h1>
        <p class="gb-auth-sub">{{ isStaff ? 'Onboard a new employee or manager to GIRO Bank.' : 'Sign up, upload your KYC and start banking in minutes.' }}</p>


              <!-- Role Selection -->
              <div v-if="isStaff" class="mb-4">
                <label class="form-label fw-medium text-secondary">{{ isStaff ? 'Onboard as' : 'Register as' }}</label>
                <div class="gb-role-tabs gb-role-tabs-2" role="tablist">
                  <button type="button" v-for="r in ['employee', 'manager']" :key="r" :class="{ active: form.role === r }" @click="form.role = r; onRoleChange()">
                    {{ r.charAt(0).toUpperCase() + r.slice(1) }}
                  </button>
                </div>
              </div>

              <!-- Customer Registration Fields -->
              <template v-if="form.role === 'customer' || !form.role">
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Full Name</label>
                  <input 
                    type="text" 
                    v-model="form.full_name" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your full name"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Email</label>
                  <input 
                    type="email" 
                    v-model="form.email" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your email"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Phone</label>
                  <input 
                    type="tel" 
                    v-model="form.phone" 
                    @input="form.phone = form.phone.replace(/\D/g, '').slice(0, 15)"
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your phone number"
                    maxlength="15"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Login Password</label>
                  <input 
                    type="password" 
                    v-model="form.login_password" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter login password (min 6 characters)"
                  />
                </div>
                <div class="mb-4">
                  <label class="form-label fw-medium text-secondary">Transaction Password</label>
                  <input 
                    type="password" 
                    v-model="form.transaction_password" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter transaction password (min 6 characters)"
                  />
                </div>
              </template>

              <!-- Employee Registration Fields -->
              <template v-else-if="form.role === 'employee'">
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Full Name</label>
                  <input 
                    type="text" 
                    v-model="form.name" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your full name"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Email</label>
                  <input 
                    type="email" 
                    v-model="form.email" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your email"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Contact Number</label>
                  <input 
                    type="tel" 
                    v-model="form.contact_number" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your contact number"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Password</label>
                  <input 
                    type="password" 
                    v-model="form.password" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter password (min 6 characters)"
                  />
                </div>
                <div class="mb-4">
                  <label class="form-label fw-medium text-secondary">Manager ID <span class="text-muted fw-normal">(optional)</span></label>
                  <input 
                    type="number" 
                    v-model="form.manager_id" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your manager's ID"
                  />
                  <small class="text-muted">Leave blank to join the main branch. Your account starts after a manager approves it.</small>
                </div>
              </template>

              <!-- Manager Registration Fields -->
              <template v-else-if="form.role === 'manager'">
                <div v-if="!managerLoggedIn" class="alert alert-warning border-0 rounded-3 mb-3" role="alert">
                  <small class="fw-medium">For safety, only a logged-in Branch Manager can add a new manager.
                    Please <router-link to="/staff/login">log in as Manager</router-link> first, then open this page again.</small>
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Full Name</label>
                  <input 
                    type="text" 
                    v-model="form.name" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your full name"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Email</label>
                  <input 
                    type="email" 
                    v-model="form.email" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your email"
                  />
                </div>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Contact Number</label>
                  <input 
                    type="tel" 
                    v-model="form.contact_number" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your contact number"
                  />
                </div>
                <div class="mb-4">
                  <label class="form-label fw-medium text-secondary">Password</label>
                  <input 
                    type="password" 
                    v-model="form.password" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter password (min 6 characters)"
                  />
                </div>
              </template>

              <!-- Message Alert -->
              <div v-if="msg" :class="['alert border-0 rounded-3 mb-3', msgType === 'error' ? 'alert-danger' : 'alert-success']" role="alert">
                <small class="fw-medium">{{ msg }}</small>
              </div>

              <!-- Submit Button -->
              <button 
                class="btn btn-primary btn-lg w-100 rounded-3 fw-semibold shadow-sm mb-3"
                @click="register" 
                :disabled="!isFormValid || loading"
              >
                <span v-if="loading" class="spinner-border spinner-border-sm me-2" role="status"></span>
                {{ getRegisterButtonText() }}
              </button>

              <!-- Login Link -->
              <div class="text-center">
                <small class="text-muted">Already have an account?</small>
                <button 
                  class="btn btn-link p-0 ms-1 text-decoration-none fw-medium"
                  @click="$router.push(isStaff ? '/staff/login' : '/login')"
                >
                  Login
                </button>
              </div>
        <div class="gb-auth-switch">
          <template v-if="isStaff">
            <span>Are you a customer?</span>
            <router-link to="/register">Go to customer sign up →</router-link>
          </template>
          <template v-else>
            <span>Bank employee or manager?</span>
            <router-link to="/staff/register">Staff Onboarding →</router-link>
          </template>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import api from "../services/api";
import { getToken, getRole } from "../services/auth";
import { ref, computed } from "vue";
import { useRouter, useRoute } from "vue-router";

const router = useRouter();
const route = useRoute();
const isStaff = computed(() => route.path.startsWith('/staff'));
const msg = ref("");
const msgType = ref("info");
const loading = ref(false);

// Only an existing manager may create another manager (the backend checks this too)
const managerLoggedIn = !!getToken() && getRole() === "manager";

const form = ref({
  role: route.path.startsWith('/staff') ? 'employee' : 'customer',
  // Customer fields
  full_name: "",
  email: "",
  phone: "",
  login_password: "",
  transaction_password: "",
  // Employee/Manager fields
  name: "",
  contact_number: "",
  password: "",
  manager_id: ""
});

const isFormValid = computed(() => {
  if (!form.value.role) return false;
  
  if (form.value.role === 'customer') {
    return form.value.full_name && 
           form.value.email && 
           form.value.phone && 
           form.value.login_password && 
           form.value.transaction_password;
  } else if (form.value.role === 'employee') {
    return form.value.name && 
           form.value.email && 
           form.value.contact_number && 
           form.value.password;
  } else if (form.value.role === 'manager') {
    return managerLoggedIn && form.value.name && 
           form.value.email && 
           form.value.contact_number && 
           form.value.password;
  }
  return false;
});

const onRoleChange = () => {
  form.value.full_name = "";
  form.value.email = "";
  form.value.phone = "";
  form.value.login_password = "";
  form.value.transaction_password = "";
  form.value.name = "";
  form.value.contact_number = "";
  form.value.password = "";
  form.value.manager_id = "";
  msg.value = "";
  msgType.value = "info";
};

const getRegisterButtonText = () => {
  if (form.value.role === 'customer') {
    return 'Continue to KYC';
  } else if (form.value.role === 'employee') {
    return 'Onboard Employee';
  } else {
    return 'Onboard Manager';
  }
};

const register = async () => {
  loading.value = true;
  msg.value = "";
  msgType.value = "info";

  try {
    if (form.value.role === 'customer') {
      const res = await api.post("/register", {
        full_name: form.value.full_name,
        email: form.value.email,
        phone: form.value.phone,
        login_password: form.value.login_password,
        transaction_password: form.value.transaction_password
      });
      
      msg.value = res.data.message;
      msgType.value = "success";
      
      setTimeout(() => {
        router.push(`/kyc-upload/${res.data.customer_id}`);
      }, 1500);
      
    } else if (form.value.role === 'employee') {
      const res = await api.post("/api/employee/register", {
        name: form.value.name,
        email: form.value.email,
        password: form.value.password,
        contact_number: form.value.contact_number,
        manager_id: form.value.manager_id ? parseInt(form.value.manager_id) : null
      });
      
      msg.value = res.data.message;
      msgType.value = res.status === 201 ? "success" : "error";
      
      if (res.status === 201) {
        setTimeout(() => {
          router.push("/staff/login");
        }, 2000);
      }
      
    } else if (form.value.role === 'manager') {
      const res = await api.post("/api/manager/register", {
        name: form.value.name,
        email: form.value.email,
        password: form.value.password,
        contact_number: form.value.contact_number
      });
      
      msg.value = res.data.message;
      msgType.value = res.status === 201 ? "success" : "error";
      
      if (res.status === 201) {
        setTimeout(() => {
          router.push("/manager-dashboard");
        }, 2000);
      }
    }
  } catch (e) {
    msg.value = e.response?.data?.message || "Registration failed. Please try again.";
    msgType.value = "error";
    console.error("Registration error:", e);
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.card {
  border-radius: 20px;
}

.form-control:focus,
.form-select:focus {
  border-color: #0d6efd;
  box-shadow: 0 0 0 0.2rem rgba(13, 110, 253, 0.25);
}

.btn-primary {
  background: linear-gradient(135deg, #0b1f3a 0%, #1e3a6b 100%);
  border: none;
  transition: all 0.3s ease;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(201, 162, 75, 0.4);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
