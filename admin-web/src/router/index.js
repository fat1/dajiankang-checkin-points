import { createRouter, createWebHistory } from 'vue-router'
import {
  DataLine,
  User,
  Location,
  Coin,
  Present,
  Tickets,
  Shop,
  DataAnalysis,
  OfficeBuilding,
  UserFilled,
  SetUp,
  Document,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

// 后台页面：meta.group 决定菜单分组，meta.hq 表示仅总管理员可见/可访问
export const appRoutes = [
  { path: 'dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '数据看板', icon: DataLine, group: '门店运营' } },
  { path: 'members', component: () => import('@/views/Members.vue'), meta: { title: '会员管理', icon: User, group: '门店运营' } },
  { path: 'checkins', component: () => import('@/views/Checkins.vue'), meta: { title: '签到记录', icon: Location, group: '门店运营' } },
  { path: 'points', component: () => import('@/views/Points.vue'), meta: { title: '积分流水', icon: Coin, group: '门店运营' } },
  { path: 'gifts', component: () => import('@/views/Gifts.vue'), meta: { title: '礼品管理', icon: Present, group: '门店运营' } },
  { path: 'orders', component: () => import('@/views/Orders.vue'), meta: { title: '兑换订单', icon: Tickets, group: '门店运营' } },
  { path: 'store', component: () => import('@/views/StoreSettings.vue'), meta: { title: '门店设置', icon: Shop, group: '门店运营' } },
  { path: 'reports', component: () => import('@/views/Reports.vue'), meta: { title: '数据报表', icon: DataAnalysis, group: '门店运营' } },
  { path: 'hq/stores', component: () => import('@/views/hq/Stores.vue'), meta: { title: '门店管理', icon: OfficeBuilding, group: '总部管理', hq: true } },
  { path: 'hq/accounts', component: () => import('@/views/hq/Accounts.vue'), meta: { title: '账号管理', icon: UserFilled, group: '总部管理', hq: true } },
  { path: 'hq/config', component: () => import('@/views/hq/Config.vue'), meta: { title: '全局规则', icon: SetUp, group: '总部管理', hq: true } },
  { path: 'hq/audit-logs', component: () => import('@/views/hq/AuditLogs.vue'), meta: { title: '操作日志', icon: Document, group: '总部管理', hq: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: () => import('@/views/Login.vue'), meta: { title: '登录', public: true } },
    {
      path: '/',
      component: () => import('@/layout/AppLayout.vue'),
      redirect: '/dashboard',
      children: appRoutes,
    },
    { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.public) return auth.token ? '/dashboard' : true
  if (!auth.token) return { path: '/login', query: { redirect: to.fullPath } }

  // 每次打开页面先向后端确认一次身份（角色、所属门店可能已变化）
  if (!auth.verified) {
    try {
      await auth.fetchMe()
    } catch (error) {
      // 仅网络故障且本地有缓存信息时放行，其余情况（401/403）一律回登录页
      if (error.response || !auth.user) {
        auth.clear()
        return { path: '/login', query: { redirect: to.fullPath } }
      }
    }
  }
  if (to.meta.hq && !auth.isHq) return '/dashboard'
  return true
})

router.afterEach((to) => {
  document.title = `${to.meta.title || '管理后台'} - 大健康签到积分管理后台`
})

export default router
