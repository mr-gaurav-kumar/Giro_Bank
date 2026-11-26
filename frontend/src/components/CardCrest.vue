<template>
  <!-- Decorative mark only: an accent gem and 1-3 dots. Intentionally has no text or tooltip. -->
  <span class="cc" aria-hidden="true" :style="{ '--acc': cardStyle.accent }">
    <svg viewBox="0 0 40 40" class="cc-gem">
      <defs>
        <linearGradient :id="gid" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#ffffff" stop-opacity=".9" />
          <stop offset=".45" :stop-color="cardStyle.accent" />
          <stop offset="1" :stop-color="cardStyle.accent" stop-opacity=".75" />
        </linearGradient>
      </defs>
      <path d="M20 3 L35 15 L20 37 L5 15 Z" :fill="`url(#${gid})`" />
      <path d="M5 15 H35 M20 3 L14 15 L20 37 L26 15 Z" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="1.1" />
    </svg>
    <span class="cc-dots"><i v-for="n in cardStyle.dots" :key="n"></i></span>
  </span>
</template>

<script setup>
import { onMounted } from "vue";
import { cardStyle, loadCardStyle } from "@/composables/useCardStyle";

const gid = "ccg" + Math.random().toString(36).slice(2, 8);
onMounted(() => loadCardStyle());
</script>

<style scoped>
.cc { display: inline-flex; flex-direction: column; align-items: center; gap: 5px; pointer-events: none; user-select: none; }
.cc-gem { width: 30px; height: 30px; filter: drop-shadow(0 4px 8px color-mix(in srgb, var(--acc) 45%, transparent)); }
.cc-dots { display: inline-flex; gap: 4px; }
.cc-dots i { width: 5px; height: 5px; border-radius: 50%; background: var(--acc); box-shadow: 0 0 0 2px color-mix(in srgb, var(--acc) 20%, transparent); }
</style>
