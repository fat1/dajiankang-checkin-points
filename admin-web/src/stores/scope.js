import { defineStore } from 'pinia'
import { hqApi } from '@/api'
import { useAuthStore } from './auth'

const SCOPE_KEY = 'djk_admin_scope_store'

function readSaved() {
  const saved = Number(localStorage.getItem(SCOPE_KEY))
  return Number.isInteger(saved) && saved > 0 ? saved : null
}

/** 总管理员的门店切换器：storeId 为 null 表示「全部门店」。门店管理员不使用。 */
export const useScopeStore = defineStore('scope', {
  state: () => ({
    storeId: readSaved(),
    stores: [],
    loading: false,
  }),
  getters: {
    /** 实际附带到请求上的门店 id（非总管理员恒为 null，由后端按账号限定）。 */
    activeStoreId(state) {
      return useAuthStore().isHq ? state.storeId : null
    },
    /** 总管理员尚未选择具体门店（需要具体门店的页面据此给出引导）。 */
    needStore(state) {
      return useAuthStore().isHq && state.storeId == null
    },
    currentStore: (state) => state.stores.find((store) => store.id === state.storeId) || null,
  },
  actions: {
    setStore(id) {
      this.storeId = id || null
      if (this.storeId) localStorage.setItem(SCOPE_KEY, String(this.storeId))
      else localStorage.removeItem(SCOPE_KEY)
    },
    /** 加载门店列表（仅总管理员）；已选门店若已不存在则回到「全部门店」。 */
    async loadStores() {
      if (!useAuthStore().isHq) return
      this.loading = true
      try {
        this.stores = await hqApi.stores()
        if (this.storeId && !this.stores.some((store) => store.id === this.storeId)) this.setStore(null)
      } finally {
        this.loading = false
      }
    },
    reset() {
      this.stores = []
      this.setStore(null)
    },
  },
})
