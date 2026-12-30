/**
 * 分页列表页的公共逻辑：下拉刷新、上拉加载更多、首屏骨架、空状态、失败重试。
 *
 * 用法：listPage({ fetchPage(page, pageSize) { return request.get(...) }, mapItem(item) {...}, ...其他页面选项 })
 *   - fetchPage 必须返回 Promise<{ total, items }>
 *   - mapItem 可选，用于把接口数据转成视图数据
 *   - 页面里调用 this.reload() 首次加载；切换筛选条件时调用 this.reload(true) 清空后重载
 *   - WXML 中配合 <list-status> 组件展示状态，其 retry 事件绑定到 onRetry
 */
const PAGE_SIZE = 20

function listPage(options) {
  const base = {
    /** 重新从第一页加载；clear 为 true 时先清空列表并显示骨架。 */
    reload: function (clear) {
      this._listSeq = (this._listSeq || 0) + 1
      if (clear) this.setData({ items: [], firstLoading: true, empty: false, finished: false })
      return this._loadPage(1)
    },

    /** 加载下一页。 */
    loadMore: function () {
      if (this.data.loading || this.data.finished) return Promise.resolve()
      return this._loadPage((this._listPage || 0) + 1)
    },

    /** 失败后的重试：已有数据则继续加载下一页，否则从头加载。 */
    onRetry: function () {
      if (this.data.items.length) this.loadMore()
      else this.reload(true)
    },

    _loadPage: function (page) {
      const self = this
      const seq = this._listSeq || 0
      this.setData({ loading: true, loadError: '' })
      return this.fetchPage(page, PAGE_SIZE).then(
        function (res) {
          if (seq !== (self._listSeq || 0)) return // 已被更新的请求取代，丢弃过期结果
          const rows = (res && res.items) || []
          const mapped = typeof self.mapItem === 'function'
            ? rows.map(function (row) { return self.mapItem(row) })
            : rows
          const items = page === 1 ? mapped : self.data.items.concat(mapped)
          const total = (res && res.total) || 0
          self._listPage = page
          self.setData({
            items: items,
            total: total,
            loading: false,
            firstLoading: false,
            finished: rows.length === 0 || items.length >= total,
            empty: items.length === 0
          })
        },
        function (err) {
          if (seq !== (self._listSeq || 0)) return
          self.setData({
            loading: false,
            firstLoading: false,
            loadError: (err && err.message) || '加载失败，请重试'
          })
        }
      )
    },

    onPullDownRefresh: function () {
      this.reload().then(function () {
        wx.stopPullDownRefresh()
      })
    },

    onReachBottom: function () {
      // 上次加载失败时不自动重试，交给用户点击「重新加载」
      if (!this.data.loadError) this.loadMore()
    }
  }

  const data = Object.assign(
    { items: [], total: 0, loading: false, firstLoading: true, finished: false, empty: false, loadError: '' },
    options.data
  )
  Page(Object.assign(base, options, { data: data }))
}

module.exports = listPage
