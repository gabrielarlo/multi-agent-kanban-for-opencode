import './style.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.config.errorHandler = (err) => {
  console.error('[vue error]', err)
  const boot = document.getElementById('app-boot')
  if (boot && boot.parentNode) {
    boot.innerHTML =
      '<div class="box" style="max-width:320px;text-align:center"><div style="color:#dc2626">App error</div><div style="font-size:12px;color:#64748b;word-break:break-word">' +
      String((err as Error)?.message || err).slice(0, 200) +
      '</div><button onclick="location.reload()" style="margin-top:8px;padding:8px 14px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;font:13px system-ui;min-height:44px;cursor:pointer">Retry</button></div>'
  }
}

app.use(createPinia())
app.use(router)

app.mount('#app')

// global promise rejection also surfaces as boot failure if mount never completed
window.addEventListener('unhandledrejection', (e) => {
  console.error('[unhandledrejection]', e.reason)
  if (!document.querySelector('[data-v-app]')) {
    const boot = document.getElementById('app-boot')
    if (boot && /Loading board/.test(boot.textContent || '')) {
      boot.innerHTML =
        '<div class="box" style="max-width:320px;text-align:center"><div style="color:#dc2626">App error</div><div style="font-size:12px;color:#64748b;word-break:break-word">' +
        String(e.reason?.message || e.reason || 'load failed').slice(0, 200) +
        '</div><button onclick="location.reload()" style="margin-top:8px;padding:8px 14px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;font:13px system-ui;min-height:44px;cursor:pointer">Retry</button></div>'
    }
  }
})

// remove stale boot if Vue mounted late after timeout fallback (safety)
const obs = new MutationObserver(() => {
  if (document.querySelector('[data-v-app]')) {
    const b = document.getElementById('app-boot')
    if (b) b.remove()
    obs.disconnect()
  }
})
obs.observe(document.getElementById('app')!, { childList: true })
