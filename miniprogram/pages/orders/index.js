const request = require('../../utils/request')
const util = require('../../utils/util')
const icons = require('../../utils/icons')
const listPage = require('../../utils/listPage')

const STATUS_TEXT = { pending: '待核销', verified: '已核销', void: '已作废' }

listPage({
  data: {
    tabs: [
      { value: '', text: '全部' },
      { value: 'pending', text: '待核销' },
      { value: 'verified', text: '已核销' },
      { value: 'void', text: '已作废' }
    ],
    status: ''
  },

  onLoad(options) {
    const status = STATUS_TEXT[options.status] ? options.status : ''
    this.setData({ status: status })
    this.reload()
    if (options.redeemed) {
      // 从礼品详情兑换成功后跳转而来
      wx.showToast({ title: '兑换成功，请到店出示核销码', icon: 'none', duration: 3000 })
    }
  },

  fetchPage(page, pageSize) {
    return request.get('/api/mp/orders', { status: this.data.status, page: page, page_size: pageSize })
  },

  mapItem(order) {
    return {
      id: order.id,
      orderNo: order.order_no,
      giftName: order.gift_name,
      image: util.fullUrl(order.gift_image) || icons.giftPlaceholder,
      cost: order.points_cost,
      storeName: order.store_name,
      status: order.status,
      statusText: STATUS_TEXT[order.status] || order.status,
      codeText: util.formatCode(order.verify_code),
      createdAt: util.shortTime(order.created_at),
      handledAt: util.shortTime(order.handled_at)
    }
  },

  onTab(event) {
    const status = event.currentTarget.dataset.value
    if (status === this.data.status) return
    this.setData({ status: status })
    this.reload(true)
  },

  onImageError(event) {
    const patch = {}
    patch['items[' + event.currentTarget.dataset.index + '].image'] = icons.giftPlaceholder
    this.setData(patch)
  }
})
