import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import store from './store'
import vuetify from './plugins/vuetify'
import { installAuth } from './services/auth'
import { loadFonts } from './plugins/webfontloader'
import './composables/useDarkMode' // Initialize dark mode
import './assets/premium-theme.css'
import './assets/staff-ui.css'
import './assets/light-theme.css'
import './assets/sidebar-toggle.css'

loadFonts()
installAuth() // send the login token with every backend call

createApp(App)
  .use(router)
  .use(store)
  .use(vuetify)
  .mount('#app')
