const request = require('../../utils/request')
const util = require('../../utils/util')
const icons = require('../../utils/icons')

Page({
  data: {
    icons: {
      store: icons.get('store', '#12A594'),
      alert: icons.get('alert', '#6B7785')
    },
    loading: true,
    loadError: '',
    gift: null,
    // 兑换按钮
    btnText: '立即兑换',
    btnDisabled: true,
    submitting: false
  },

  onLoad(options) {
    this._id = Number(options.id)
    this.load()
  },

  onPullDownRefresh() {
    this.load().then(function () {
      wx.stopPullDownRefresh()
    })
  },

  /** 加载礼品详情。 */
  load() {
    const self = this
    this.setData({ loading: true, loadError: '' })
    return request.get('/api/mp/gifts/' + this._id).then(
      function (res) {
        let btnText = '立即兑换'
        let btnDisabled = false
        if (res.stock <= 0) {
          btnText = '已兑完'
          btnDisabled = true
        } else if (res.my_points < res.points_cost) {
          btnText = '还差 ' + (res.points_cost - res.my_points) + ' 分'
          btnDisabled = true
        }
        self.setData({
          loading: false,
          gift: {
            id: res.id,
            name: res.name,
            image: util.fullUrl(res.image_url) || icons.giftPlaceholder,
            description: res.description,
            cost: res.points_cost,
            stock: res.stock,
            storeName: res.store_name,
            storeAddress: res.store_address,
            myPoints: res.my_points
          },
          btnText: btnText,
          btnDisabled: btnDisabled
        })
      },
      function (err) {
        self.setData({ loading: false, loadError: (err && err.message) || '加载失败，请重试' })
      }
    )
  },

  onImageError() {
    this.setData({ 'gift.image': icons.giftPlaceholder })
  },

  /** 点击兑换：二次确认后提交。 */
  onRedeem() {
    const self = this
    const gift = this.data.gift
    if (!gift || this.data.btnDisabled || this.data.submitting) return
    wx.showModal({
      title: '确认兑换',
      content: '将使用「' + gift.storeName + '」的 ' + gift.cost + ' 积分兑换「' + gift.name + '」，兑换后请到该门店出示核销码领取。',
      confirmText: '确认兑换',
      confirmColor: '#12A594',
      success: function (res) {
        if (res.confirm) self.submit()
      }
    })
  },

  submit() {
    const self = this
    if (this.data.submitting) return
    this.setData({ submitting: true })
    request.post('/api/mp/orders', { gift_id: this._id }).then(
      function () {
        // 跳到订单页（待核销），由订单页提示到店出示核销码；保持按钮禁用直到页面被替换
        wx.redirectTo({
          url: '/pages/orders/index?status=pending&redeemed=1',
          fail: function () {
            self.setData({ submitting: false })
          }
        })
      },
      function (err) {
        self.setData({ submitting: false })
        wx.showModal({
          title: '兑换失败',
          content: (err && err.message) || '兑换失败，请稍后重试',
          showCancel: false,
          confirmText: '知道了',
          confirmColor: '#12A594'
        })
        // 库存或积分可能已变化，刷新详情
        self.load()
      }
    )
  }
})
