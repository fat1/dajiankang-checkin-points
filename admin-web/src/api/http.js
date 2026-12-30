import axios from 'axios'
import { ElMessage } from 'element-plus'

// 由 main.js 注入，避免 http <-> store <-> router 循环依赖
export const httpContext = {
  getToken: () => '',
  getScopeStoreId: () => null, // 总管理员当前选中的门店；null 表示全部门店或非总管理员
  onUnauthorized: () => {},
}

const http = axios.create({ baseURL: '/api', timeout: 30000 })

/** 运营接口（非登录、非总部接口）才自动附带门店范围。 */
function isScopedUrl(url = '') {
  return url.startsWith('/admin/') && !url.startsWith('/admin/auth/') && !url.startsWith('/admin/hq/')
}

/** 去掉空字符串 / null / undefined 的查询参数。 */
function cleanParams(params) {
  const result = {}
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== '' && value !== null && value !== undefined) result[key] = value
  }
  return result
}

http.interceptors.request.use((config) => {
  const token = httpContext.getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`

  const params = cleanParams(config.params)
  const scopeId = httpContext.getScopeStoreId()
  // 调用方显式传了 store_id（如总部编辑指定门店）时不覆盖
  if (scopeId != null && isScopedUrl(config.url) && params.store_id === undefined) {
    params.store_id = scopeId
  }
  config.params = params
  return config
})

/** 从错误响应中取出中文提示。 */
async function extractMessage(error) {
  if (!error.response) {
    return error.code === 'ECONNABORTED' ? '请求超时，请稍后重试' : '网络异常，请确认后端服务已启动'
  }
  let data = error.response.data
  if (data instanceof Blob) {
    // 导出接口出错时返回的也是 blob，需要转回 JSON
    try {
      data = JSON.parse(await data.text())
    } catch {
      data = null
    }
  }
  const detail = data?.detail
  if (Array.isArray(detail)) {
    return String(detail[0]?.msg || '提交的数据有误').replace(/^Value error,\s*/, '')
  }
  if (typeof detail === 'string' && detail) return detail
  return `请求失败（${error.response.status}）`
}

http.interceptors.response.use(
  (response) => (response.config.responseType === 'blob' ? response : response.data),
  async (error) => {
    const message = await extractMessage(error)
    error.message = message
    if (error.response?.status === 401) httpContext.onUnauthorized()
    // grouping 合并相同提示，避免并发请求同时失败时刷屏
    if (!error.config?.silent) ElMessage({ type: 'error', message, grouping: true })
    return Promise.reject(error)
  },
)

/**
 * 带鉴权下载导出文件，文件名取自 Content-Disposition 的 filename*=UTF-8''...
 * @param {string} url 接口地址
 * @param {object} params 查询参数
 * @param {string} fallbackName 响应头缺失文件名时使用
 */
export async function download(url, params, fallbackName = '导出.xlsx') {
  const response = await http.get(url, { params, responseType: 'blob', timeout: 120000 })
  const disposition = response.headers['content-disposition'] || ''
  const match = disposition.match(/filename\*=UTF-8''([^;]+)/i)
  let filename = fallbackName
  if (match) {
    try {
      filename = decodeURIComponent(match[1].trim())
    } catch {
      filename = fallbackName
    }
  }
  const link = document.createElement('a')
  link.href = URL.createObjectURL(response.data)
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  return filename
}

export default http
