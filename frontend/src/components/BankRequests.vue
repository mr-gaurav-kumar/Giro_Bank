<template>
  <section v-if="open.length || showDone" class="br-wrap">
    <div class="br-head">
      <div class="br-icon"><FileWarning :size="20" /></div>
      <div class="br-title">
        <h5>{{ open.length ? 'Action needed from you' : 'Bank requests' }}</h5>
        <p v-if="open.length">GIRO Bank is asking for the following. Please complete {{ open.length === 1 ? 'it' : 'them' }} to keep your account running smoothly.</p>
        <p v-else>All requests from the bank are complete. Thank you!</p>
      </div>
      <button v-if="done.length" type="button" class="br-toggle" @click="showDone = !showDone">
        {{ showDone ? 'Hide completed' : `Completed (${done.length})` }}
      </button>
    </div>

    <ul class="br-list">
      <li v-for="r in open" :key="r.id" class="br-item">
        <span class="br-tag">{{ r.category }}</span>
        <p>{{ r.message }}</p>
        <small>Requested on {{ fmt(r.created_at) }}</small>
      </li>
      <template v-if="showDone">
        <li v-for="r in done" :key="r.id" class="br-item done">
          <span class="br-tag ok"><CheckCircle2 :size="12" /> Completed</span>
          <p>{{ r.message }}</p>
          <small>Requested on {{ fmt(r.created_at) }}</small>
        </li>
      </template>
    </ul>
    <p v-if="open.length" class="br-help">
      Questions? Write to <a href="mailto:gauravkr.pro@gmail.com">gauravkr.pro@gmail.com</a> or raise a request under Disputes.
    </p>
  </section>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { FileWarning, CheckCircle2 } from "lucide-vue-next";

const remarks = ref([]);
const showDone = ref(false);
const open = computed(() => remarks.value.filter((r) => r.status === "Open"));
const done = computed(() => remarks.value.filter((r) => r.status !== "Open"));
const fmt = (d) => (d ? new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "");

onMounted(async () => {
  const id = localStorage.getItem("customer_id");
  if (!id) return;
  try {
    const res = await fetch(`${process.env.VUE_APP_API_URL || ""}/api/customer/${id}/remarks`);
    if (res.ok) remarks.value = await res.json();
  } catch (e) {
    /* no banner if the backend is down */
  }
});
</script>

<style scoped>
.br-wrap {
  border-radius: 18px; padding: 18px 20px; margin-bottom: 24px;
  background: linear-gradient(135deg, #fff8eb 0%, #fff3dc 100%);
  border: 1px solid #fcd9a0; box-shadow: 0 10px 26px rgba(245, 158, 11, .1);
}
.br-head { display: flex; gap: 14px; align-items: flex-start; }
.br-icon { width: 42px; height: 42px; border-radius: 12px; flex-shrink: 0; display: grid; place-items: center; background: #f59e0b; color: #fff; box-shadow: 0 6px 14px rgba(245, 158, 11, .35); }
.br-title { flex: 1; min-width: 0; }
.br-title h5 { margin: 0 0 2px; font-weight: 800; color: #7c2d12; font-size: 1.05rem; }
.br-title p { margin: 0; color: #9a3412; font-size: .88rem; }
.br-toggle { border: 1px solid #fcd9a0; background: #fff; color: #9a3412; border-radius: 999px; padding: 5px 12px; font-size: .78rem; font-weight: 700; white-space: nowrap; }
.br-list { list-style: none; margin: 14px 0 0; padding: 0; display: grid; gap: 10px; }
.br-item { background: #fff; border: 1px solid #fde7c2; border-radius: 12px; padding: 12px 14px; }
.br-item p { margin: 6px 0 4px; color: #1f2937; font-weight: 600; font-size: .95rem; }
.br-item small { color: #9ca3af; font-size: .76rem; }
.br-item.done { opacity: .75; }
.br-item.done p { font-weight: 500; }
.br-tag { display: inline-flex; align-items: center; gap: 4px; font-size: .7rem; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; color: #b45309; background: #fef3c7; padding: 3px 8px; border-radius: 999px; }
.br-tag.ok { color: #047857; background: #d1fae5; }
.br-help { margin: 12px 0 0; font-size: .8rem; color: #9a3412; }
.br-help a { color: #0a5cff; font-weight: 700; text-decoration: none; }

:global([data-theme="dark"]) .br-wrap { background: #2a1d07; border-color: #5c3d0a; }
:global([data-theme="dark"]) .br-title h5 { color: #fde68a; }
:global([data-theme="dark"]) .br-title p, :global([data-theme="dark"]) .br-help { color: #fcd34d; }
:global([data-theme="dark"]) .br-item { background: #1e293b; border-color: #5c3d0a; }
:global([data-theme="dark"]) .br-item p { color: #f1f5f9; }
</style>
