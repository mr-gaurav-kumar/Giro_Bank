<template>
  <div class="pp" :style="{ '--pp-size': size + 'px' }">
    <div class="pp-pic" :class="{ busy: avatar.busy }">
      <img v-if="avatar.url" :src="avatar.url" alt="Profile picture" />
      <span v-else>{{ initials || '?' }}</span>
      <button v-if="editable" type="button" class="pp-cam" :disabled="avatar.busy" title="Change photo" @click="pick">
        <Loader2 v-if="avatar.busy" :size="15" class="pp-spin" /><Camera v-else :size="15" />
      </button>
    </div>
    <div v-if="editable" class="pp-actions">
      <button type="button" class="pp-link" :disabled="avatar.busy" @click="pick">{{ avatar.url ? 'Change photo' : 'Add photo' }}</button>
      <button v-if="avatar.url" type="button" class="pp-link pp-remove" :disabled="avatar.busy" @click="remove">Remove</button>
    </div>
    <small v-if="editable && !msg" class="pp-hint">JPG, PNG or WEBP · up to {{ MAX_PHOTO_MB }} MB</small>
    <small v-if="msg" class="pp-msg" :class="{ err: isError }">{{ msg }}</small>
    <input ref="file" type="file" accept="image/jpeg,image/png,image/webp" class="d-none" @change="onFile" />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { Camera, Loader2 } from "lucide-vue-next";
import { avatar, loadAvatar, uploadAvatar, removeAvatar, MAX_PHOTO_MB } from "@/composables/useAvatar";

defineProps({
  size: { type: Number, default: 96 },
  initials: { type: String, default: "" },
  editable: { type: Boolean, default: true },
});
const file = ref(null);
const msg = ref("");
const isError = ref(false);
const say = (t, err = false) => { msg.value = t; isError.value = err; setTimeout(() => { if (msg.value === t) msg.value = ""; }, 3500); };

onMounted(() => loadAvatar());
const pick = () => file.value && file.value.click();
const onFile = async (e) => {
  const f = e.target.files && e.target.files[0];
  e.target.value = "";
  if (!f) return;
  try { await uploadAvatar(f); say("Photo updated"); } catch (err) { say(err.message, true); }
};
const remove = async () => {
  try { await removeAvatar(); say("Photo removed"); } catch (err) { say(err.message, true); }
};
</script>

<style scoped>
.pp { display: flex; flex-direction: column; align-items: center; gap: 6px; }
.pp-pic { position: relative; width: var(--pp-size); height: var(--pp-size); border-radius: 50%; flex-shrink: 0;
  background: linear-gradient(135deg, #0b1f3a, #1a3561); color: #fff; display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: calc(var(--pp-size) * .34); box-shadow: 0 0 0 4px #fff, 0 0 0 6px #c9a227, 0 10px 24px rgba(11, 31, 58, .18); }
.pp-pic img { width: 100%; height: 100%; object-fit: cover; border-radius: 50%; }
.pp-pic.busy img, .pp-pic.busy span { opacity: .5; }
.pp-cam { position: absolute; right: -2px; bottom: -2px; width: 32px; height: 32px; border-radius: 50%; border: 3px solid #fff;
  background: #c9a227; color: #0b1f3a; display: flex; align-items: center; justify-content: center; padding: 0; }
.pp-cam:hover { background: #e3c35a; }
.pp-actions { display: flex; gap: 12px; margin-top: 8px; }
.pp-link { border: 0; background: none; padding: 0; font-size: .82rem; font-weight: 700; color: #1d4ed8; }
.pp-link:hover { text-decoration: underline; }
.pp-remove { color: #b91c1c; }
.pp-hint { color: #94a3b8; font-size: .72rem; }
.pp-msg { font-size: .78rem; color: #15803d; font-weight: 600; }
.pp-msg.err { color: #b91c1c; }
.pp-spin { animation: pp-rot 1s linear infinite; }
@keyframes pp-rot { to { transform: rotate(360deg); } }
</style>
