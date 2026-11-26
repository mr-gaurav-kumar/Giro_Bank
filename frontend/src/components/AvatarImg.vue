<template>
  <!-- Covers the round initials badge with the profile picture, when there is one -->
  <img v-if="avatar.url" :src="avatar.url" alt="Profile picture" class="av-img" />
</template>

<script setup>
import { onMounted } from "vue";
import { avatar, loadAvatar } from "@/composables/useAvatar";
onMounted(() => loadAvatar());
</script>

<style scoped>
.av-img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; border-radius: inherit; }
</style>
