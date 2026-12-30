const request = require('../../utils/request')
const util = require('../../utils/util')
const listPage = require('../../utils/listPage')

const TYPE_TEXT = { checkin: '签到', redeem: '兑换', refund: '作废退回', expire: '过期' }

listPage({
  data: {
    // 门店筛选：0 表示全部门店
    storeId: 0,
    filters: [{ id: 0, name: '全部门店' }]
  },

  onLoad(options) {
    const storeId = Number(options.store_id) || 0
    this.setData({ storeId: storeId })
    this.reload()
    this.loadFilters()
  },

  /** 筛选项取自用户已有积分账户的门店；加载失败不影响列表，仅保留「全部门店」。 */
  loadFilters() {
    const self = this
    request.get('/api/mp/me/summary').then(
      function (res) {
        const filters = [{ id: 0, name: '全部门店' }].concat(
          (res.accounts || []).map(function (item) {
            return { id: item.store_id, name: item.store_name }
          })
        )
        self.setData({ filters: filters })
      },
      function () {}
    )
  },

  fetchPage(page, pageSize) {
    return request.get('/api/mp/points/ledger', {
      store_id: this.data.storeId || undefined,
      page: page,
      page_size: pageSize
    })
  },

  mapItem(entry) {
    return {
      id: entry.id,
      typeText: TYPE_TEXT[entry.type] || entry.type,
      type: entry.type,
      storeName: entry.store_name,
      remark: entry.remark,
      createdAt: util.shortTime(entry.created_at),
      positive: entry.delta >= 0,
      deltaText: (entry.delta > 0 ? '+' : '') + entry.delta,
      balance: entry.balance_after
    }
  },

  onFilter(event) {
    const storeId = event.currentTarget.dataset.id
    if (storeId === this.data.storeId) return
    this.setData({ storeId: storeId })
    this.reload(true)
  }
})
