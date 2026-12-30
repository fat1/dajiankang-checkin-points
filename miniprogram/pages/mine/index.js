const request = require('../../utils/request')
const util = require('../../utils/util')
const icons = require('../../utils/icons')

Page({
  data: {
    icons: {
      chevronWhite: icons.get('chevronRight', '#FFFFFF', 2.2),
      chevron: icons.get('chevronRight', '#B9C3CE', 2.2),
      store: icons.get('store', '#12A594')
    },
    menus: [
      { key: 'orders', text: '兑换订单', icon: icons.get('order', '#12A594'), url: '/pages/orders/index' },
      { key: 'ledger', text: '积分明细', icon: icons.get('list', '#12A594'), url: '/pages/ledger/index' },
      { key: 'checkins', text: '签到记录', icon: icons.get('clock', '#12A594'), url: '/pages/checkins/index' },
      { key: 'profile', text: '完善资料', icon: icons.get('edit', '#12A594'), url: '/pages/profile/index' }
    ],
    loading: true,
    loaded: false,
    loadError: '',
    avatar: icons.avatar,
    nickname: '',
    totalCheckins: 0,
    totalPoints: 0,
    accounts: []
  },

  onShow() {
    util.syncTabBar(this, 2)
    this.load()
  },

  onPullDownRefresh() {
    this.load().then(function () {
      wx.stopPullDownRefresh()
    })
  },

  /** 加载个人汇总：会员资料、总签到次数、总积分、各门店积分账户。 */
  load() {
    const self = this
    this.setData({ loading: true, loadError: '' })
    return request.get('/api/mp/me/summary').then(
      function (res) {
        const member = res.member || {}
        const app = getApp()
        if (app && app.globalData) app.globalData.member = member
        self.setData({
          loading: false,
          loaded: true,
          avatar: util.fullUrl(member.avatar_url) || icons.avatar,
          nickname: member.nickname || '',
          totalCheckins: res.total_checkins || 0,
          totalPoints: res.total_points || 0,
          accounts: (res.accounts || []).map(function (item) {
            return {
              storeId: item.store_id,
              storeName: item.store_name,
              points: item.points,
              count: item.checkin_count,
              lastText: item.last_checkin_at ? util.shortTime(item.last_checkin_at) : '暂无签到'
            }
          })
        })
      },
      function (err) {
        const message = (err && err.message) || '加载失败，请重试'
        self.setData({ loading: false, loadError: message })
        if (self.data.loaded) util.toast(message)
      }
    )
  },

  onAvatarError() {
    this.setData({ avatar: icons.avatar })
  },

  goProfile() {
    wx.navigateTo({ url: '/pages/profile/index' })
  },

  openMenu(event) {
    wx.navigateTo({ url: event.currentTarget.dataset.url })
  },

  /** 点击门店账户：查看该门店的积分明细。 */
  openAccount(event) {
    wx.navigateTo({ url: '/pages/ledger/index?store_id=' + event.currentTarget.dataset.id })
  },

  goCheckin() {
    wx.switchTab({ url: '/pages/checkin/index' })
  }
})
