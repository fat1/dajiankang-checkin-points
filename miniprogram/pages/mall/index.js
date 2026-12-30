const request = require('../../utils/request')
const stores = require('../../utils/stores')
const util = require('../../utils/util')
const icons = require('../../utils/icons')

Page({
  data: {
    icons: {
      store: icons.get('store', '#FFFFFF'),
      chevronDown: icons.get('chevronDown', '#FFFFFF', 2.2)
    },
    // 当前门店（与签到页共用）
    store: null,
    currentStoreId: 0,
    storeList: [],
    pickerShow: false,
    // 本店积分余额与礼品
    myPoints: 0,
    gifts: [],
    loading: true,
    loaded: false,
    loadError: ''
  },

  onShow() {
    util.syncTabBar(this, 1)
    // 每次进入都刷新：门店可能在签到页被切换，积分和库存也可能变化
    this.load()
  },

  onPullDownRefresh() {
    this.load().then(function () {
      wx.stopPullDownRefresh()
    })
  },

  /** 刷新门店列表（沿用最近一次定位坐标），再加载当前门店的礼品与积分余额。 */
  load() {
    const self = this
    this._seq = (this._seq || 0) + 1
    const seq = this._seq
    this.setData({ loading: true, loadError: '' })
    return stores
      .fetch(null)
      .then(function () {
        const store = stores.current()
        // 门店变了（如在签到页切换过）：先清空旧门店的礼品
        if ((store ? store.id : 0) !== self.data.currentStoreId) {
          self.setData({ gifts: [], myPoints: 0, loaded: false })
        }
        self.syncStore()
        if (!store) return { my_points: 0, items: [] }
        return request.get('/api/mp/gifts', { store_id: store.id })
      })
      .then(function (res) {
        if (seq !== self._seq) return // 期间又切换了门店，丢弃过期结果
        const points = res.my_points || 0
        self.setData({
          myPoints: points,
          gifts: (res.items || []).map(function (gift) {
            return self.toView(gift, points)
          }),
          loading: false,
          loaded: true
        })
      })
      .catch(function (err) {
        if (seq !== self._seq) return
        const message = (err && err.message) || '加载失败，请重试'
        self.setData({ loading: false, loadError: message })
        // 已有礼品展示时不替换成失败页，只做轻提示
        if (self.data.gifts.length) util.toast(message)
      })
  },

  /** 把全局门店状态同步到页面。 */
  syncStore() {
    const store = stores.current()
    this.setData({
      store: store ? { id: store.id, name: store.name } : null,
      currentStoreId: store ? store.id : 0,
      storeList: stores.state.stores.map(function (item) {
        return {
          id: item.id,
          name: item.name,
          address: item.address,
          distanceText: util.formatDistance(item.distance_m),
          points: item.my_points
        }
      })
    })
  },

  /** 礼品接口数据转视图数据：计算按钮文案与是否可兑换。 */
  toView(gift, points) {
    let btnText = '立即兑换'
    let disabled = false
    if (gift.stock <= 0) {
      btnText = '已兑完'
      disabled = true
    } else if (points < gift.points_cost) {
      btnText = '还差 ' + (gift.points_cost - points) + ' 分'
      disabled = true
    }
    return {
      id: gift.id,
      name: gift.name,
      image: util.fullUrl(gift.image_url) || icons.giftPlaceholder,
      cost: gift.points_cost,
      stock: gift.stock,
      soldOut: gift.stock <= 0,
      btnText: btnText,
      disabled: disabled
    }
  },

  /** 图片加载失败时换成占位图。 */
  onImageError(event) {
    const index = event.currentTarget.dataset.index
    const key = 'gifts[' + index + '].image'
    const patch = {}
    patch[key] = icons.giftPlaceholder
    this.setData(patch)
  },

  openPicker() {
    if (!this.data.storeList.length) return
    this.setData({ pickerShow: true })
  },

  closePicker() {
    this.setData({ pickerShow: false })
  },

  onSelectStore(event) {
    stores.setCurrent(event.detail.id)
    this.setData({ pickerShow: false, gifts: [], loaded: false })
    this.load()
  },

  onRetry() {
    this.load()
  },

  openGift(event) {
    wx.navigateTo({ url: '/pages/gift/index?id=' + event.currentTarget.dataset.id })
  }
})
