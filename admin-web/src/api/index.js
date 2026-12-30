// 全部后端接口。门店范围（store_id）由 http 拦截器按顶部门店切换器自动附带。
import http, { download } from './http'

export const authApi = {
  login: (data) => http.post('/admin/auth/login', data),
  me: () => http.get('/admin/auth/me', { silent: true }),
  changePassword: (data) => http.post('/admin/auth/password', data),
}

export const storeApi = {
  get: () => http.get('/admin/store'),
  // storeId 仅总部「门店管理」编辑指定门店时传入
  update: (data, storeId) => http.put('/admin/store', data, storeId ? { params: { store_id: storeId } } : undefined),
}

export const memberApi = {
  list: (params) => http.get('/admin/members', { params }),
  detail: (id) => http.get(`/admin/members/${id}`),
  export: (params) => download('/admin/members/export', params, '会员列表.xlsx'),
}

export const checkinApi = {
  list: (params) => http.get('/admin/checkins', { params }),
  export: (params) => download('/admin/checkins/export', params, '签到记录.xlsx'),
}

export const pointApi = {
  list: (params) => http.get('/admin/points', { params }),
  export: (params) => download('/admin/points/export', params, '积分流水.xlsx'),
}

export const giftApi = {
  list: (params) => http.get('/admin/gifts', { params }),
  create: (data) => http.post('/admin/gifts', data),
  update: (id, data) => http.put(`/admin/gifts/${id}`, data),
  upload: (file) => {
    const form = new FormData()
    form.append('file', file)
    return http.post('/admin/upload', form)
  },
}

export const orderApi = {
  list: (params) => http.get('/admin/orders', { params }),
  verify: (id) => http.post(`/admin/orders/${id}/verify`),
  void: (id) => http.post(`/admin/orders/${id}/void`),
  export: (params) => download('/admin/orders/export', params, '兑换订单.xlsx'),
}

export const statsApi = {
  overview: () => http.get('/admin/stats/overview'),
  trend: (days = 30) => http.get('/admin/stats/trend', { params: { days } }),
  hotGifts: () => http.get('/admin/stats/hot-gifts'),
  storeCompare: () => http.get('/admin/stats/store-compare'),
  report: (params) => http.get('/admin/stats/report', { params }),
  exportReport: (params) => download('/admin/stats/report/export', params, '报表.xlsx'),
}

export const hqApi = {
  stores: () => http.get('/admin/hq/stores'),
  createStore: (data) => http.post('/admin/hq/stores', data),
  setStoreAccess: (id, enabled) => http.put(`/admin/hq/stores/${id}/access`, { enabled }),
  deleteStore: (id) => http.delete(`/admin/hq/stores/${id}`),
  batchRules: (data) => http.post('/admin/hq/stores/batch-rules', data),

  accounts: () => http.get('/admin/hq/accounts'),
  createAccount: (data) => http.post('/admin/hq/accounts', data),
  updateAccount: (id, data) => http.put(`/admin/hq/accounts/${id}`, data),
  deleteAccount: (id) => http.delete(`/admin/hq/accounts/${id}`),

  getConfig: () => http.get('/admin/hq/config'),
  updateConfig: (data) => http.put('/admin/hq/config', data),

  auditLogs: (params) => http.get('/admin/hq/audit-logs', { params }),
}
