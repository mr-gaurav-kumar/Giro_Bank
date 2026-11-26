<template>
  <div class="gb-auth-split font-sans">
    <!-- Brand panel -->
    <aside class="gb-auth-brand">
      <div class="gb-auth-brand-glow"></div>
      <router-link to="/" class="d-inline-block position-relative">
        <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="gb-auth-brand-logo" />
      </router-link>
      <div class="gb-auth-brand-copy">
        <h2>{{ isStaff ? 'Staff portal for the GIRO Bank team.' : 'Banking made simple, secure and smart.' }}</h2>
        <p>{{ isStaff ? 'Review KYC, resolve customer issues and manage your team, all in one place.' : 'Check your balance, send money, pay bills and chat with your AI money coach, all in one place.' }}</p>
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
        <span class="gb-auth-kicker">{{ isStaff ? 'Staff portal' : 'Welcome back' }}</span>
        <h1 class="gb-auth-title">{{ isStaff ? 'Employee & Manager login' : 'Sign in to Net Banking' }}</h1>
        <p class="gb-auth-sub">{{ isStaff ? 'For GIRO Bank employees and managers. Sign in with your work email.' : 'Sign in with your account number and login password.' }}</p>


              <!-- Role Selection -->
              <div v-if="isStaff" class="mb-4">
                <label class="form-label fw-medium text-secondary">Login as</label>
                <div class="gb-role-tabs gb-role-tabs-2" role="tablist">
                  <button type="button" v-for="r in ['employee', 'manager']" :key="r" :class="{ active: form.role === r }" @click="form.role = r; onRoleChange()">
                    {{ r.charAt(0).toUpperCase() + r.slice(1) }}
                  </button>
                </div>
              </div>

              <!-- Customer Login Fields -->
              <template v-if="form.role === 'customer' || !form.role">
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Account Number</label>
                  <input 
                    type="text" 
                    v-model="form.account_number" 
                    @input="form.account_number = form.account_number.replace(/\D/g, '').slice(0, 15)"
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your account number"
                    maxlength="15"
                  />
                  <small v-if="form.account_number && form.account_number.length !== 15" class="text-danger">Account number must be 15 digits</small>
                </div>
                <div class="mb-4">
                  <label class="form-label fw-medium text-secondary">Login Password</label>
                  <input 
                    type="password" 
                    v-model="form.password" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your password"
                  />
                </div>
                <div class="text-end mb-3" style="margin-top:-12px">
                  <router-link to="/forgot" class="small fw-semibold">Forgot password?</router-link>
                </div>
              </template>

              <!-- Employee/Manager Login Fields -->
              <template v-else>
                <div class="mb-3">
                  <label class="form-label fw-medium text-secondary">Email</label>
                  <input 
                    type="email" 
                    v-model="form.email" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your email"
                  />
                </div>
                <div class="mb-4">
                  <label class="form-label fw-medium text-secondary">Password</label>
                  <input 
                    type="password" 
                    v-model="form.password" 
                    class="form-control form-control-lg border-2"
                    placeholder="Enter your password"
                  />
                </div>
              </template>

              <!-- Error Message -->
              <div v-if="errorMessage" class="alert alert-danger border-0 rounded-3 mb-3" role="alert">
                <small class="fw-medium">{{ errorMessage }}</small>
              </div>

              <!-- Success Message -->
              <div v-if="successMessage" class="alert alert-success border-0 rounded-3 mb-3" role="alert">
                <small class="fw-medium">{{ successMessage }}</small>
              </div>

              <!-- Submit Button -->
              <button 
                class="btn btn-primary btn-lg w-100 rounded-3 fw-semibold shadow-sm mb-3"
                @click="login" 
                :disabled="!isFormValid || loading"
              >
                <span v-if="loading" class="spinner-border spinner-border-sm me-2" role="status"></span>
                {{ form.role === 'customer' || !form.role ? 'Send OTP' : 'Login' }}
              </button>

              <!-- Register Link -->
              <div class="text-center">
                <small class="text-muted">{{ isStaff ? 'New staff member?' : "Don't have an account?" }}</small>
                <button 
                  class="btn btn-link p-0 ms-1 text-decoration-none fw-medium"
                  @click="$router.push(isStaff ? '/staff/register' : '/register')"
                >
                  {{ isStaff ? 'Staff Onboarding' : 'Register' }}
                </button>
              </div>
        <div class="gb-auth-switch">
          <template v-if="isStaff">
            <span>Are you a customer?</span>
            <router-link to="/login">Go to customer login →</router-link>
          </template>
          <template v-else>
            <span>Bank employee or manager?</span>
            <router-link to="/staff/login">Staff login →</router-link>
          </template>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import api from "../services/api";
import { saveLogin } from "../services/auth";
import { ref, computed } from "vue";
import { useRouter, useRoute } from "vue-router";

const router = useRouter();
const route = useRoute();
const isStaff = computed(() => route.path.startsWith('/staff')); 

const form = ref({ 
  role: route.path.startsWith('/staff') ? 'employee' : 'customer',
  account_number: "", 
  email: "",
  password: "" 
});
const errorMessage = ref("");
const successMessage = ref("");
const loading = ref(false);

const isFormValid = computed(() => {
  if (!form.value.role) return false;
  if (form.value.role === 'customer') {
    return form.value.account_number && form.value.account_number.length === 15 && form.value.password;
  } else {
    return form.value.email && form.value.password;
  }
});

const onRoleChange = () => {
  form.value.account_number = "";
  form.value.email = "";
  form.value.password = "";
  errorMessage.value = "";
  successMessage.value = "";
};

const login = async () => {
  errorMessage.value = "";
  successMessage.value = "";
  loading.value = true;

  try {
    if (form.value.role === 'customer') {
      const res = await api.post("/login", {
        account_number: form.value.account_number,
        password: form.value.password
      });
      
      if (res.status === 200) {
        successMessage.value = "OTP sent to your email. Please verify.";
        localStorage.setItem("temp_account_number", form.value.account_number);
        setTimeout(() => {
          router.push("/verify");
        }, 1500);
      }
    } else {
      // Staff login: try the selected tab first. If that email is not found there,
      // try the other staff role, so a Manager always lands on the Manager dashboard.
      const order = form.value.role === 'manager' ? ['manager', 'employee'] : ['employee', 'manager'];
      let lastErr = null;
      for (const role of order) {
        try {
          const res = await api.post(`/api/${role}/login`, {
            email: form.value.email,
            password: form.value.password
          });
          if (res.status === 201 || res.data?.message === "Login successful") {
            saveLogin(res.data.token, role);
            if (role === 'manager') {
              localStorage.setItem("manager_id", res.data.manager_id);
              localStorage.setItem("manager_name", res.data.name || "Manager");
              localStorage.setItem("manager_email", res.data.email);
              localStorage.setItem("user_role", "manager");
              router.push("/manager-dashboard");
            } else {
              localStorage.setItem("employee_id", res.data.employee_id);
              localStorage.setItem("employee_name", res.data.name || "Employee");
              localStorage.setItem("employee_email", res.data.email);
              localStorage.setItem("employee_designation", res.data.designation || "");
              localStorage.setItem("user_role", "employee");
              router.push("/employee-dashboard");
            }
            return;
          }
        } catch (e) {
          const msg = e.response?.data?.message || "";
          // Wrong password for an existing account: stop and show that error.
          if (!/does not exist/i.test(msg)) throw e;
          lastErr = e;
        }
      }
      if (lastErr) throw lastErr;
    }
  } catch (err) {
    errorMessage.value = err.response?.data?.message || "Login failed. Please check your credentials.";
    console.error("Login error:", err);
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
