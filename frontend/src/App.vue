<template>
  <v-app>
    <v-main>
      <router-view :key="$route.path.startsWith('/staff') ? 'staff' : 'main'"/>
      <SidebarToggle />
    </v-main>
  </v-app>
</template>

<script>
import SidebarToggle from '@/components/SidebarToggle.vue'

export default {
  name: 'App',
  components: { SidebarToggle },

  data: () => ({
    //
  }),
}
</script>
