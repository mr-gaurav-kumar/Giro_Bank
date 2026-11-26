<template>
  <!-- Open/close button for the customer sidebars (pages with a .sidebar element) -->
  <template v-if="hasSidebar">
    <button
      type="button"
      class="gb-sb-toggle"
      :title="collapsed ? 'Open menu' : 'Close menu'"
      :aria-label="collapsed ? 'Open menu' : 'Close menu'"
      @click="toggle"
    >
      <Menu class="gb-sb-ico-mobile" :size="18" />
      <component :is="collapsed ? PanelLeftOpen : PanelLeftClose" class="gb-sb-ico-desktop" :size="16" />
    </button>
    <div v-if="mobileOpen" class="gb-sb-scrim" @click="closeMobile"></div>
  </template>
</template>

<script setup>
import { ref, watch, nextTick, onMounted, onBeforeUnmount } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Menu, PanelLeftClose, PanelLeftOpen } from "lucide-vue-next";
import { useSidebar } from "@/composables/useSidebar";

const { collapsed, mobileOpen, toggle, closeMobile } = useSidebar();
const route = useRoute();
const router = useRouter();
const hasSidebar = ref(false);

const check = async () => {
  await nextTick();
  setTimeout(() => { hasSidebar.value = !!document.querySelector(".sidebar"); }, 60);
};
// Clicking the GIRO Bank logo in any sidebar takes you back to the dashboard
const onLogoClick = (e) => {
  if (!e.target.closest || !e.target.closest(".sidebar .gb-sidebar-logo")) return;
  const target = route.path.startsWith("/manager") ? "/manager-dashboard" : "/dashboard";
  closeMobile();
  if (route.path !== target) router.push(target);
};
onMounted(() => { check(); document.addEventListener("click", onLogoClick); });
onBeforeUnmount(() => document.removeEventListener("click", onLogoClick));
watch(() => route.fullPath, () => { closeMobile(); check(); });
</script>
