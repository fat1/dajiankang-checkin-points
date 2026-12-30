import { defineStore } from 'pinia'
import { authApi } from '@/api'

const TOKEN_KEY = 'djk_admin_token'
const USER_KEY = 'djk_admin_user'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

/** 登录态：令牌与当前账号信息。 */
export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: readUser(),
    verified: false, // 本次打开页面后是否已向后端确认过身份
  }),
  getters: {
    isHq: (state) => state.user?.role === 'hq',
    roleText: (state) => (state.user?.role === 'hq' ? '总管理员' : '门店管理员'),
  },
  actions: {
    setUser(user) {
      this.user = user
      localStorage.setItem(USER_KEY, JSON.stringify(user))
    },
    async login(username, password) {
      const result = await authApi.login({ username, password })
      this.token = result.token
      localStorage.setItem(TOKEN_KEY, result.token)
      this.setUser(result.user)
      this.verified = true
    },
    async fetchMe() {
      this.setUser(await authApi.me())
      this.verified = true
    },
    clear() {
      this.token = ''
      this.user = null
      this.verified = false
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },
  },
})
