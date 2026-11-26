<template>
  <div class="ss-root" :class="{ 'ss-dark': isDarkMode, collapsed: collapsed }">
    <!-- Sidebar -->
    <aside class="ss-sidebar" :class="{ open: mobileOpen }">
      <div class="ss-brand" role="link" title="Go to dashboard" @click="router.push(basePath)">
        <img v-if="collapsed" :src="require('@/assets/brand/logo-mark.png')" alt="GIRO Bank" class="ss-logo ss-logo-mark" />
        <img v-else :src="isDarkMode ? require('@/assets/brand/logo-light.png') : require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="ss-logo" />
        <span class="ss-portal">{{ portalLabel }}</span>
      </div>

      <div class="ss-user">
        <button type="button" class="ss-avatar" title="Profile photo" @click="showPhoto = true">
          {{ initials }}
          <AvatarImg />
          <span class="ss-avatar-cam"><Camera :size="11" /></span>
        </button>
        <div class="ss-user-text">
          <div class="ss-user-name">{{ userName }}</div>
          <div class="ss-user-role">
            <span class="ss-dot"></span>{{ roleLabel }}
          </div>
        </div>
      </div>

      <nav class="ss-nav">
        <p class="ss-nav-title">Workspace</p>
        <button
          v-for="item in navItems"
          :key="item.path"
          type="button"
          class="ss-nav-item"
          :class="{ active: isActive(item.path) }"
          @click="go(item.path)"
        >
          <component :is="item.icon" :size="18" class="ss-nav-icon" />
          <span>{{ item.label }}</span>
          <span v-if="item.badge" class="ss-nav-badge">{{ item.badge }}</span>
        </button>
      </nav>

      <div class="ss-bottom">
        <button type="button" class="ss-nav-item" @click="toggleDarkMode">
          <component :is="isDarkMode ? Sun : Moon" :size="18" class="ss-nav-icon" />
          <span>{{ isDarkMode ? 'Light mode' : 'Dark mode' }}</span>
        </button>
        <button type="button" class="ss-signout" @click="logout">
          <LogOut :size="16" />
          <span>Sign out</span>
        </button>
        <p class="ss-copy">&copy; 2025 GIRO Bank &middot; Staff use only</p>
      </div>
    </aside>

    <div v-if="mobileOpen" class="ss-scrim" @click="closeMobile"></div>

    <!-- Profile photo (employee / manager) -->
    <div v-if="showPhoto" class="sd-modal-back" @click.self="showPhoto = false">
      <div class="sd-modal ss-photo-modal">
        <div class="sd-modal-head">
          <h3>Your profile photo</h3>
          <button type="button" class="sd-icon-btn" @click="showPhoto = false"><X :size="16" /></button>
        </div>
        <div class="sd-modal-body text-center">
          <ProfilePhoto :size="120" :initials="initials" />
          <h4 class="ss-photo-name">{{ userName }}</h4>
          <p class="ss-photo-role">{{ roleLabel }}</p>
        </div>
      </div>
    </div>

    <!-- Main -->
    <div class="ss-main">
      <header class="ss-topbar">
        <button type="button" class="ss-burger" @click="toggle" :title="collapsed ? 'Open menu' : 'Close menu'" aria-label="Open or close menu">
          <Menu class="ss-ico-mobile" :size="20" />
          <component :is="collapsed ? PanelLeftOpen : PanelLeftClose" class="ss-ico-desktop" :size="18" />
        </button>
        <div class="ss-crumbs">
          <span class="ss-crumb-root">{{ portalLabel }}</span>
          <ChevronRight :size="14" class="ss-crumb-sep" />
          <span class="ss-crumb-here">{{ currentLabel }}</span>
        </div>
        <div class="ss-top-right">
          <span class="ss-date">{{ today }}</span>
          <span class="ss-secure"><ShieldCheck :size="14" /> Secure session</span>
        </div>
      </header>
      <main class="ss-content">
        <router-view></router-view>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRouter, useRoute } from "vue-router";
import { LogOut, Moon, Sun, Menu, ChevronRight, ShieldCheck, PanelLeftClose, PanelLeftOpen, Camera, X } from "lucide-vue-next";
import AvatarImg from "@/components/AvatarImg.vue";
import ProfilePhoto from "@/components/ProfilePhoto.vue";
const showPhoto = ref(false);
import { useSidebar } from "@/composables/useSidebar";
import { useDarkMode } from "@/composables/useDarkMode";

const props = defineProps({
  portalLabel: { type: String, required: true },
  roleLabel: { type: String, required: true },
  userName: { type: String, default: "Staff" },
  basePath: { type: String, required: true },
  navItems: { type: Array, required: true },
  storageKeys: { type: Array, default: () => [] },
});

const router = useRouter();
const route = useRoute();
const { isDarkMode, toggleDarkMode } = useDarkMode();
const { collapsed, mobileOpen, toggle, closeMobile } = useSidebar();

const initials = computed(() =>
  (props.userName || "S").split(" ").filter(Boolean).map((n) => n[0]).join("").toUpperCase().slice(0, 2)
);

const today = new Date().toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });

const isActive = (path) => {
  if (path === props.basePath) return route.path === path || route.path === path + "/";
  return route.path === path || route.path.startsWith(path + "/");
};

const currentLabel = computed(() => {
  const item = props.navItems.find((i) => isActive(i.path));
  if (item) return item.label;
  // Page not in this sidebar: name it from the address instead of showing "Overview"
  const last = route.path.replace(/\/+$/, "").split("/").pop() || "";
  const names = { "fund-requests": "Add Money Requests", "cash-deposit": "Cash Deposit", "pending-kyc": "Pending KYC", "customer-issues": "Customer Issues" };
  if (names[last]) return names[last];
  if (!last || last.endsWith("-dashboard")) return "Overview";
  return last.split("-").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
});

const go = (path) => {
  closeMobile();
  router.push(path);
};

const logout = () => {
  [...props.storageKeys, "user_role", "auth_token"].forEach((k) => localStorage.removeItem(k));
  router.push("/staff/login");
};
</script>

<style scoped>
.ss-root {
  --ss-bg: #f3f5fa;
  --ss-surface: #ffffff;
  --ss-border: #e4e8f1;
  --ss-text: #0f172a;
  --ss-muted: #64748b;
  min-height: 100vh;
  background: var(--ss-bg);
  color: var(--ss-text);
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.ss-root.ss-dark {
  --ss-bg: #060d1c;
  --ss-surface: #0d1a30;
  --ss-border: #1c2d4a;
  --ss-text: #e6edf8;
  --ss-muted: #8ea0bd;
}

/* Sidebar */
.ss-sidebar {
  position: fixed; inset: 0 auto 0 0; width: 264px; z-index: 1030;
  display: flex; flex-direction: column;
  background:
    radial-gradient(420px 260px at -10% -5%, rgba(30, 167, 255, .18), transparent 60%),
    linear-gradient(180deg, #050b18 0%, #0a1830 100%);
  border-right: 1px solid rgba(255,255,255,.06);
  padding: 22px 16px 16px;
  overflow-y: auto;
  transition: transform .25s ease;
}
.ss-brand { padding: 2px 8px 20px; border-bottom: 1px solid rgba(255,255,255,.07); }
.ss-brand { cursor: pointer; }
.ss-logo { height: 30px; width: auto; display: block; }
.ss-portal {
  display: inline-block; margin-top: 10px; font-size: .68rem; font-weight: 700;
  letter-spacing: .14em; text-transform: uppercase; color: #8fe3ff;
  background: rgba(30,167,255,.1); border: 1px solid rgba(30,167,255,.25);
  padding: 3px 9px; border-radius: 999px;
}
.ss-user {
  display: flex; align-items: center; gap: 12px; margin: 18px 0 8px;
  padding: 12px; border-radius: 14px;
  background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.06);
}
.ss-avatar {
  position: relative; border: 0; padding: 0; cursor: pointer;
  width: 40px; height: 40px; border-radius: 12px; flex-shrink: 0;
  display: grid; place-items: center; font-weight: 800; font-size: .9rem; color: #fff;
  background: linear-gradient(135deg, #0a5cff 0%, #1ea7ff 60%, #4fe3ff 100%);
  box-shadow: 0 6px 16px rgba(30,167,255,.35);
}
.ss-avatar-cam { position: absolute; right: -4px; bottom: -4px; width: 18px; height: 18px; border-radius: 50%;
  background: #c9a227; color: #0b1f3a; display: grid; place-items: center; border: 2px solid #fff; }
.ss-photo-modal { max-width: 380px; }
.ss-photo-name { margin: 18px 0 2px; font-weight: 800; font-size: 1.15rem; }
.ss-photo-role { color: var(--ss-muted, #64748b); margin: 0; font-size: .86rem; }
.ss-user-text { min-width: 0; }
.ss-user-name { color: #fff; font-weight: 700; font-size: .95rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ss-user-role { color: #9fb2cf; font-size: .78rem; display: flex; align-items: center; gap: 6px; }
.ss-dot { width: 7px; height: 7px; border-radius: 50%; background: #22c55e; box-shadow: 0 0 0 3px rgba(34,197,94,.18); }

.ss-nav { flex: 1; margin-top: 14px; display: flex; flex-direction: column; gap: 4px; }
.ss-nav-title { color: #5f7394; font-size: .68rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; margin: 6px 10px 6px; }
.ss-nav-item {
  position: relative; display: flex; align-items: center; gap: 12px; width: 100%;
  padding: 10px 12px; border: 0; border-radius: 11px; background: transparent;
  color: #a9b8d0; font-weight: 600; font-size: .9rem; text-align: left;
  transition: background .18s, color .18s;
}
.ss-nav-item:hover { background: rgba(255,255,255,.06); color: #fff; }
.ss-nav-item.active {
  color: #fff;
  background: linear-gradient(90deg, rgba(30,167,255,.22), rgba(30,167,255,.04));
  box-shadow: inset 0 0 0 1px rgba(30,167,255,.25);
}
.ss-nav-item.active::before {
  content: ""; position: absolute; left: -16px; top: 9px; bottom: 9px; width: 3px;
  border-radius: 0 3px 3px 0; background: #1ea7ff; box-shadow: 0 0 12px #1ea7ff;
}
.ss-nav-item.active .ss-nav-icon { color: #38c6ff; }

.ss-bottom { border-top: 1px solid rgba(255,255,255,.07); padding-top: 12px; display: flex; flex-direction: column; gap: 8px; }
.ss-signout {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  padding: 10px; border-radius: 11px; font-weight: 700; font-size: .88rem;
  color: #fca5a5; background: rgba(239,68,68,.08); border: 1px solid rgba(239,68,68,.25);
  transition: background .18s, color .18s;
}
.ss-signout:hover { background: rgba(239,68,68,.18); color: #fff; }
.ss-copy { color: #4f6386; font-size: .7rem; text-align: center; margin: 4px 0 0; }

/* Main */
.ss-main { margin-left: 264px; min-height: 100vh; display: flex; flex-direction: column; }
.ss-topbar {
  position: sticky; top: 0; z-index: 1020;
  display: flex; align-items: center; gap: 14px;
  padding: 14px 32px;
  background: color-mix(in srgb, var(--ss-bg) 82%, transparent);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--ss-border);
}
.ss-burger { display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--ss-border); background: var(--ss-surface); color: var(--ss-text); border-radius: 10px; padding: 7px 8px; cursor: pointer; transition: color .15s, border-color .15s; }
.ss-burger:hover { color: #0a84ff; border-color: #1ea7ff; }
.ss-ico-mobile { display: none; }

/* Desktop: collapsed icon rail */
.ss-sidebar { transition: width .25s ease, transform .25s ease, padding .25s ease; }
.ss-main { transition: margin-left .25s ease; }
@media (min-width: 992px) {
  .ss-root.collapsed .ss-sidebar { width: 78px; padding: 22px 10px 16px; overflow-x: hidden; }
  .ss-root.collapsed .ss-main { margin-left: 78px; }
  .ss-root.collapsed .ss-brand { padding: 2px 0 16px; text-align: center; }
  .ss-root.collapsed .ss-logo-mark { height: 34px; margin: 0 auto; }
  .ss-root.collapsed .ss-portal,
  .ss-root.collapsed .ss-user-text,
  .ss-root.collapsed .ss-nav-title,
  .ss-root.collapsed .ss-nav-item span,
  .ss-root.collapsed .ss-signout span,
  .ss-root.collapsed .ss-copy { display: none; }
  .ss-root.collapsed .ss-user { justify-content: center; padding: 8px; }
  .ss-root.collapsed .ss-nav-item { justify-content: center; padding: 11px 0; }
  .ss-root.collapsed .ss-nav-item.active::before { left: -10px; }
  .ss-root.collapsed .ss-nav-badge { position: absolute; top: 3px; right: 6px; min-width: 16px; height: 16px; font-size: .62rem; padding: 0 4px; }
  .ss-root.collapsed .ss-signout { padding: 10px 0; }
}
.ss-crumbs { display: flex; align-items: center; gap: 6px; font-size: .86rem; }
.ss-crumb-root { color: var(--ss-muted); font-weight: 600; }
.ss-crumb-sep { color: var(--ss-muted); }
.ss-crumb-here { color: var(--ss-text); font-weight: 700; }
.ss-top-right { margin-left: auto; display: flex; align-items: center; gap: 12px; }
.ss-date { color: var(--ss-muted); font-size: .84rem; font-weight: 600; }
.ss-secure {
  display: inline-flex; align-items: center; gap: 6px; font-size: .76rem; font-weight: 700;
  color: #0f9f6e; background: rgba(16,185,129,.1); border: 1px solid rgba(16,185,129,.25);
  padding: 4px 10px; border-radius: 999px;
}
.ss-content { flex: 1; }
.ss-scrim { display: none; }

@media (max-width: 991px) {
  .ss-sidebar { transform: translateX(-100%); }
  .ss-sidebar.open { transform: none; box-shadow: 0 0 60px rgba(0,0,0,.5); }
  .ss-scrim { display: block; position: fixed; inset: 0; background: rgba(5,11,24,.5); z-index: 1025; }
  .ss-main { margin-left: 0; }
  .ss-ico-mobile { display: block; }
  .ss-ico-desktop { display: none; }
  .ss-topbar { padding: 12px 16px; }
  .ss-date, .ss-secure { display: none; }
  .ss-crumb-root, .ss-crumb-sep { display: none; }
}

/* ---------- LIGHT THEME (white sidebar). Delete this block for the dark navy sidebar. ---------- */
.ss-root:not(.ss-dark) .ss-sidebar {
  background:
    radial-gradient(420px 260px at -10% -5%, rgba(30, 167, 255, .08), transparent 60%),
    #f6f9ff;
  border-right: 1px solid #dfe8f5;
  box-shadow: 4px 0 24px rgba(11, 31, 58, .04);
}
.ss-root:not(.ss-dark) .ss-brand { border-bottom-color: #eef1f6; }
.ss-root:not(.ss-dark) .ss-portal { color: #0a6fd6; background: rgba(30,167,255,.08); border-color: rgba(30,167,255,.25); }
.ss-root:not(.ss-dark) .ss-user { background: #f5f8fd; border-color: #e6eaf2; }
.ss-root:not(.ss-dark) .ss-user-name { color: #0b1f3a; }
.ss-root:not(.ss-dark) .ss-user-role { color: #64748b; }
.ss-root:not(.ss-dark) .ss-nav-title { color: #94a3b8; }
.ss-root:not(.ss-dark) .ss-nav-item { color: #475569; }
.ss-root:not(.ss-dark) .ss-nav-item:hover { background: #f1f6ff; color: #0a5cff; }
.ss-root:not(.ss-dark) .ss-nav-item.active { color: #0a5cff; background: linear-gradient(90deg, rgba(30,167,255,.14), rgba(30,167,255,.03)); box-shadow: inset 0 0 0 1px rgba(30,167,255,.2); }
.ss-root:not(.ss-dark) .ss-nav-item.active .ss-nav-icon { color: #0a84ff; }
.ss-root:not(.ss-dark) .ss-bottom { border-top-color: #eef1f6; }
.ss-root:not(.ss-dark) .ss-signout { color: #dc2626; background: #fff; border-color: rgba(239,68,68,.3); }
.ss-root:not(.ss-dark) .ss-signout:hover { background: rgba(239,68,68,.07); color: #b91c1c; }
.ss-root:not(.ss-dark) .ss-copy { color: #94a3b8; }
.ss-root:not(.ss-dark) { --ss-bg: #eef4fc; --ss-border: #dfe8f5; }
.ss-root:not(.ss-dark) .ss-topbar { background: rgba(238,244,252,.88); }
.ss-root:not(.ss-dark) .ss-user { background: #eaf2fd; border-color: #dbe7f7; }
</style>
