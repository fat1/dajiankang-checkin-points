import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import './styles/tokens.css'
import './styles/global.css'

import App from './App.vue'
import router from './router'
import { httpContext } from './api/http'
import { useAuthStore } from './stores/auth'
import { useScopeStore } from './stores/scope'

const app = createApp(App)
app.use(createPinia())

// 给 http 层注入登录态与门店范围
const auth = useAuthStore()
const scope = useScopeStore()
httpContext.getToken = () => auth.token
httpContext.getScopeStoreId = () => scope.activeStoreId
httpContext.onUnauthorized = () => {
  auth.clear()
  const current = router.currentRoute.value
  if (current.path !== '/login') {
    router.replace({ path: '/login', query: { redirect: current.fullPath } })
  }
}

app.use(router)
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')
