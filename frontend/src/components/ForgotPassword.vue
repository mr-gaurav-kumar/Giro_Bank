<template>
  <div class="gb-auth-split font-sans">
    <!-- Brand panel -->
    <aside class="gb-auth-brand">
      <div class="gb-auth-brand-glow"></div>
      <router-link to="/" class="d-inline-block position-relative">
        <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="gb-auth-brand-logo" />
      </router-link>
      <div class="gb-auth-brand-copy">
        <h2>Forgot your password? No problem.</h2>
        <p>We will send a one-time password (OTP) to your registered email. Use it to set a new login password.</p>
        <img :src="require('@/assets/brand/banner-hero.jpg')" alt="GIRO Bank" class="gb-auth-brand-img" />
        <ul class="gb-auth-points">
          <li>OTP valid for 10 minutes</li>
          <li>Only 5 tries per OTP</li>
          <li>Your money and details stay safe</li>
        </ul>
      </div>
      <small class="gb-auth-brand-foot">© GIRO Bank · gauravkr.pro@gmail.com</small>
    </aside>

    <!-- Form panel -->
    <main class="gb-auth-main">
      <div class="gb-auth-card">
        <div class="d-flex justify-content-between align-items-center mb-4">
          <router-link to="/login" class="gb-back-home mb-0">← Back to login</router-link>
          <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="gb-auth-mobile-logo" />
        </div>
        <span class="gb-auth-kicker">Reset password · Step {{ step }} of 2</span>
        <h1 class="gb-auth-title">{{ step === 1 ? 'Get an OTP on email' : 'Set a new password' }}</h1>
        <p class="gb-auth-sub">
          {{ step === 1 ? 'Enter the email you used when you opened your account.' : `We sent a 6-digit OTP to ${form.email}.` }}
        </p>

        <form v-if="step === 1" @submit.prevent="sendOtp">
          <div class="mb-4">
            <label class="form-label fw-medium text-secondary">Registered email</label>
            <input v-model.trim="form.email" type="email" class="form-control form-control-lg border-2" placeholder="you@example.com" autocomplete="email" />
          </div>
          <div v-if="msg" :class="['alert border-0 rounded-3 mb-3', ok ? 'alert-success' : 'alert-danger']"><small class="fw-medium">{{ msg }}</small></div>
          <button type="submit" class="btn btn-primary btn-lg w-100 rounded-3 fw-semibold shadow-sm mb-3" :disabled="!validEmail || loading">
            <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>Send OTP
          </button>
        </form>

        <form v-else @submit.prevent="resetPassword">
          <div class="mb-3">
            <label class="form-label fw-medium text-secondary">OTP</label>
            <input v-model="form.otp" @input="form.otp = form.otp.replace(/\D/g, '').slice(0, 6)" inputmode="numeric"
                   class="form-control form-control-lg border-2 text-center fp-otp" placeholder="••••••" />
          </div>
          <div class="mb-3">
            <label class="form-label fw-medium text-secondary">New login password</label>
            <input v-model="form.new_password" type="password" class="form-control form-control-lg border-2" placeholder="At least 6 characters" autocomplete="new-password" />
          </div>
          <div class="mb-4">
            <label class="form-label fw-medium text-secondary">Confirm new password</label>
            <input v-model="form.confirm" type="password" class="form-control form-control-lg border-2" placeholder="Type it again" autocomplete="new-password" />
            <small v-if="form.confirm && form.confirm !== form.new_password" class="text-danger">Passwords do not match</small>
          </div>
          <div v-if="msg" :class="['alert border-0 rounded-3 mb-3', ok ? 'alert-success' : 'alert-danger']"><small class="fw-medium">{{ msg }}</small></div>
          <button type="submit" class="btn btn-primary btn-lg w-100 rounded-3 fw-semibold shadow-sm mb-3" :disabled="!canReset || loading">
            <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>Reset password
          </button>
          <div class="d-flex justify-content-between">
            <button type="button" class="btn btn-link p-0 small" @click="step = 1; msg = ''">Change email</button>
            <button type="button" class="btn btn-link p-0 small" :disabled="loading" @click="sendOtp">Resend OTP</button>
          </div>
        </form>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { useRouter } from "vue-router";
import api from "../services/api";

const router = useRouter();
const step = ref(1);
const form = ref({ email: "", otp: "", new_password: "", confirm: "" });
const msg = ref("");
const ok = ref(false);
const loading = ref(false);

const validEmail = computed(() => /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(form.value.email));
const canReset = computed(() => form.value.otp.length === 6 && form.value.new_password.length >= 6 &&
  form.value.new_password === form.value.confirm);

const sendOtp = async () => {
  loading.value = true; msg.value = "";
  try {
    const res = await api.post("/forgot_password", { email: form.value.email });
    ok.value = true; msg.value = res.data.message;
    step.value = 2;
  } catch (e) {
    ok.value = false; msg.value = e.response?.data?.message || "Could not send the OTP. Please try again.";
  } finally { loading.value = false; }
};

const resetPassword = async () => {
  loading.value = true; msg.value = "";
  try {
    const res = await api.post("/reset_password", {
      email: form.value.email, otp: form.value.otp, new_password: form.value.new_password,
    });
    ok.value = true; msg.value = `${res.data.message}. Taking you to login...`;
    setTimeout(() => router.push("/login"), 1800);
  } catch (e) {
    ok.value = false; msg.value = e.response?.data?.message || "Could not reset the password.";
  } finally { loading.value = false; }
};
</script>

<style scoped>
.fp-otp { letter-spacing: .5em; font-weight: 800; font-size: 1.4rem; }
</style>
