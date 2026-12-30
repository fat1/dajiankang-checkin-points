import { computed, reactive, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useScopeStore } from '@/stores/scope'

const PAGE_SIZES = [10, 20, 50, 100]
const DEFAULT_PAGE_SIZE = 20

/**
 * 表格页通用逻辑：筛选条件 + 分页 + 加载态 + 导出，并把筛选与页码同步到地址栏 query（刷新不丢失）。
 *
 * @param {object} options
 * @param {(params: object) => Promise<any>} options.fetcher 列表接口；返回 {total, items} 或数组
 * @param {(params: object) => Promise<any>} [options.exporter] 导出接口（接收筛选条件）
 * @param {object} [options.defaults] 筛选条件及其默认值；含 start_date/end_date 时自动提供 dateRange
 * @param {string[]} [options.numberKeys] 需要从地址栏还原为数字的筛选项
 * @param {boolean} [options.paginated] 是否分页，默认 true
 * @param {boolean} [options.scoped] 顶部门店切换后是否自动重新加载，默认 true
 * @param {boolean} [options.immediate] 是否立即加载，默认 true
 * @returns 响应式对象：filters/page/pageSize/items/total/raw/loading/exporting 及 search/reset/reload 等方法
 */
export function useTablePage({
  fetcher,
  exporter,
  defaults = {},
  numberKeys = [],
  paginated = true,
  scoped = true,
  immediate = true,
}) {
  const route = useRoute()
  const router = useRouter()
  const scope = useScopeStore()

  // 从地址栏还原筛选条件
  const filters = reactive({ ...defaults })
  for (const key of Object.keys(defaults)) {
    const value = route.query[key]
    if (typeof value === 'string' && value !== '') {
      filters[key] = numberKeys.includes(key) ? Number(value) : value
    }
  }
  const queryPage = Number.parseInt(route.query.page, 10)
  const queryPageSize = Number.parseInt(route.query.page_size, 10)

  const state = reactive({
    filters,
    page: queryPage > 0 ? queryPage : 1,
    pageSize: PAGE_SIZES.includes(queryPageSize) ? queryPageSize : DEFAULT_PAGE_SIZE,
    pageSizes: PAGE_SIZES,
    paginated,
    items: [],
    total: 0,
    raw: null, // 接口原始返回，便于读取 summary 等附加字段
    loading: false,
    exporting: false,
    canExport: Boolean(exporter),
  })

  /** 非空的筛选条件。 */
  function activeFilters() {
    const result = {}
    for (const [key, value] of Object.entries(filters)) {
      if (value !== '' && value !== null && value !== undefined) result[key] = value
    }
    return result
  }

  function syncQuery() {
    const query = { ...activeFilters() }
    if (paginated && state.page > 1) query.page = state.page
    if (paginated && state.pageSize !== DEFAULT_PAGE_SIZE) query.page_size = state.pageSize
    router.replace({ query })
  }

  let requestSeq = 0
  async function load() {
    const seq = ++requestSeq
    state.loading = true
    try {
      const params = activeFilters()
      if (paginated) Object.assign(params, { page: state.page, page_size: state.pageSize })
      const result = await fetcher(params)
      if (seq !== requestSeq) return // 丢弃过期响应
      state.raw = result
      state.items = Array.isArray(result) ? result : result.items
      state.total = Array.isArray(result) ? result.length : result.total
      // 当前页已超出总页数（数据减少或地址栏页码过大）时回到最后一页
      const lastPage = Math.max(1, Math.ceil(state.total / state.pageSize))
      if (paginated && state.page > lastPage) {
        state.page = lastPage
        syncQuery()
        await load()
      }
    } catch {
      // 错误提示已由 http 拦截器统一弹出
    } finally {
      if (seq === requestSeq) state.loading = false
    }
  }

  function search() {
    state.page = 1
    syncQuery()
    return load()
  }

  function reset() {
    Object.assign(filters, defaults)
    return search()
  }

  function changePage(page) {
    state.page = page
    syncQuery()
    return load()
  }

  function changePageSize(size) {
    state.pageSize = size
    return search()
  }

  async function exportFile() {
    if (!exporter || state.exporting) return
    state.exporting = true
    try {
      await exporter(activeFilters())
      ElMessage.success('导出成功，文件已开始下载')
    } catch {
      // 提示已统一弹出
    } finally {
      state.exporting = false
    }
  }

  // 日期区间选择器的双向绑定（对应 start_date / end_date）
  const dateRange = computed({
    get: () => (filters.start_date && filters.end_date ? [filters.start_date, filters.end_date] : null),
    set: (value) => {
      filters.start_date = value?.[0] || ''
      filters.end_date = value?.[1] || ''
    },
  })

  if (scoped) watch(() => scope.activeStoreId, search)
  if (immediate) load()

  return Object.assign(state, { dateRange, search, reset, reload: load, changePage, changePageSize, exportFile })
}
