import { ref, watch } from "vue";

// One shared open/closed state for every sidebar in the app (customer, employee, manager).
// Desktop: "collapsed" shrinks the sidebar to an icon rail. Mobile: "mobileOpen" slides it in.
const KEY = "gb_sidebar_collapsed";
let saved = false;
try { saved = localStorage.getItem(KEY) === "true"; } catch (e) { /* ignore */ }

const collapsed = ref(saved);
const mobileOpen = ref(false);

const apply = () => {
  if (typeof document === "undefined") return;
  document.documentElement.classList.toggle("gb-sb-collapsed", collapsed.value);
  document.documentElement.classList.toggle("gb-sb-open", mobileOpen.value);
};
watch([collapsed, mobileOpen], () => {
  try { localStorage.setItem(KEY, String(collapsed.value)); } catch (e) { /* ignore */ }
  apply();
}, { immediate: true });

const isMobile = () => typeof window !== "undefined" && window.innerWidth < 992;

export function useSidebar() {
  const toggle = () => {
    if (isMobile()) mobileOpen.value = !mobileOpen.value;
    else collapsed.value = !collapsed.value;
  };
  const closeMobile = () => { mobileOpen.value = false; };
  return { collapsed, mobileOpen, toggle, closeMobile };
}
