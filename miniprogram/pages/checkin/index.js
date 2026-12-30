const request = require('../../utils/request')
const stores = require('../../utils/stores')
const location = require('../../utils/location')
const util = require('../../utils/util')
const icons = require('../../utils/icons')

// 回到页面时，距上次定位超过该时长才重新定位（微信对 getLocation 有调用频率限制）
const RELOCATE_INTERVAL = 60 * 1000

// 签到失败时的下一步指引
const FAIL_GUIDES = {
  OUT_OF_RANGE: '请靠近门店后再次点击签到',
  LOW_ACCURACY: '请打开手机 GPS 与 WLAN，移步到开阔位置后重试',
  DAILY_LIMIT: '明天再来签到吧',
  DAILY_TOTAL_LIMIT: '明天再来签到吧',
  WEEKLY_LIMIT: '下周再来签到吧',
  CHECKIN_CLOSED: '可切换到其他门店签到',
  STORE_CLOSED: '可切换到其他门店签到',
  ACTIVITY_INACTIVE: '请留意门店的活动通知'
}

Page({
  data: {
    icons: {
      pin: icons.get('pin', '#FFFFFF'),
      chevronDown: icons.get('chevronDown', '#FFFFFF', 2.2),
      navigate: icons.get('navigate', '#FFFFFF'),
      target: icons.get('target', '#12A594'),
      checkWhite: icons.get('check', '#FFFFFF', 2.6),
      checkPrimary: icons.get('check', '#12A594', 2.6),
      alertWarning: icons.get('alert', '#F5A524'),
      alertGray: icons.get('alert', '#9AA5B1'),
      alertDanger: icons.get('alert', '#E5484D'),
      coin: icons.get('coin', '#12A594'),
      clock: icons.get('clock', '#12A594'),
      pinPrimary: icons.get('pin', '#12A594')
    },
    // 定位状态：locating 定位中 / ok 成功 / denied 用户拒绝授权 / failed 其他失败
    locState: 'locating',
    locMessage: '',
    // 门店列表是否已加载、加载失败提示
    storesLoaded: false,
    loadError: '',
    // 当前门店视图数据
    store: null,
    currentStoreId: 0,
    storeList: [],
    pickerShow: false,
    // 签到按钮：state 为 locating / ready / done / out / closed / noloc / nostore
    btn: { state: 'locating', title: '定位中', sub: '正在获取您的位置' },
    submitting: false,
    // 签到结果弹层
    result: null,
    displayPoints: 0
  },

  onLoad() {
    this._loc = 'locating' // 定位状态的真实值，render 时同步到 data
    this._locMessage = ''
    this._locatedAt = 0
    this.locateAndLoad(false)
  },

  onShow() {
    util.syncTabBar(this, 0)
    if (!this._shown) {
      this._shown = true
      return
    }
    if (this.data.submitting) return
    if (this._loc === 'ok' && Date.now() - this._locatedAt < RELOCATE_INTERVAL) {
      // 刚定位过：只刷新门店数据（积分可能在商城被兑换，门店也可能被切换）
      this.loadStores(null)
    } else {
      // 包含此前被拒绝授权的情况：用户可能已在系统设置里开启，回到页面时自动重试
      this.locateAndLoad(true)
    }
  },

  onUnload() {
    this.stopRolling()
  },

  onPullDownRefresh() {
    this.locateAndLoad(false).then(function () {
      wx.stopPullDownRefresh()
    })
  },

  /**
   * 获取定位并拉取门店列表（按距离排序）。
   * silent 为 true 时不把按钮切回「定位中」，避免回到页面时闪烁。
   */
  locateAndLoad(silent) {
    const self = this
    if (this._locating) return this._locating
    if (!silent) {
      this._loc = 'locating'
      this.render()
    }
    this._locating = location
      .get(false)
      .then(
        function (coords) {
          self._loc = 'ok'
          self._locMessage = ''
          self._locatedAt = Date.now()
          return self.loadStores(coords)
        },
        function (err) {
          // 静默刷新时的偶发失败（如调用过于频繁）不覆盖此前成功的定位状态
          const keepOk = silent && self._loc === 'ok' && !err.denied
          if (!keepOk) {
            self._loc = err.denied ? 'denied' : 'failed'
            self._locMessage = err.message
          }
          // 定位失败也要展示门店信息
          return self.loadStores(null)
        }
      )
      .then(function () {
        self._locating = null
      })
    return this._locating
  },

  /** 拉取门店列表并刷新视图；失败时记录提示，不抛出。 */
  loadStores(coords) {
    const self = this
    return stores.fetch(coords).then(
      function () {
        self._loadError = ''
        self.render()
      },
      function (err) {
        self._loadError = err.message || '门店加载失败'
        self.render()
      }
    )
  },

  /** 根据定位状态与当前门店计算签到按钮的状态与文案。 */
  computeBtn(store) {
    if (!store) {
      if (this._loc === 'locating' && !stores.state.loaded) {
        return { state: 'locating', title: '定位中', sub: '正在获取您的位置' }
      }
      return { state: 'nostore', title: '暂无门店', sub: '暂无可签到的门店' }
    }
    if (!store.checkin_enabled) {
      return { state: 'closed', title: '签到已关闭', sub: '本店暂未开放签到' }
    }
    if (store.checked_today) {
      return { state: 'done', title: '今日已签到', sub: '明天再来' }
    }
    if (this._loc === 'locating') {
      return { state: 'locating', title: '定位中', sub: '正在获取您的位置' }
    }
    if (this._loc !== 'ok') {
      return { state: 'noloc', title: '无法定位', sub: this._loc === 'denied' ? '点击开启权限' : '点击重新定位' }
    }
    if (!store.in_range) {
      return { state: 'out', title: '不在范围内', sub: '到店后点击重试' }
    }
    return { state: 'ready', title: '立即签到', sub: '可得 ' + store.points_per_checkin + ' 积分' }
  },

  /** 把全局门店状态与定位状态同步到页面数据。 */
  render() {
    const store = stores.current()
    const hasDistance = !!store && store.distance_m !== null && store.distance_m !== undefined
    const view = store
      ? {
          id: store.id,
          name: store.name,
          address: store.address,
          latitude: store.latitude,
          longitude: store.longitude,
          radius: store.radius_m,
          reward: store.points_per_checkin,
          points: store.my_points,
          count: store.my_checkin_count,
          hasDistance: hasDistance,
          distanceText: hasDistance ? util.formatDistance(store.distance_m) : '',
          inRange: store.in_range
        }
      : null
    const storeList = stores.state.stores.map(function (item) {
      return {
        id: item.id,
        name: item.name,
        address: item.address,
        distanceText: util.formatDistance(item.distance_m),
        points: item.my_points
      }
    })
    this.setData({
      locState: this._loc,
      locMessage: this._locMessage || '',
      storesLoaded: stores.state.loaded,
      loadError: this._loadError || '',
      store: view,
      currentStoreId: view ? view.id : 0,
      storeList: storeList,
      btn: this.computeBtn(store)
    })
  },

  // ---------- 门店切换 ----------

  openPicker() {
    if (!this.data.storeList.length) return
    this.setData({ pickerShow: true })
  },

  closePicker() {
    this.setData({ pickerShow: false })
  },

  onSelectStore(event) {
    stores.setCurrent(event.detail.id)
    this.setData({ pickerShow: false })
    this.render()
  },

  /** 打开地图查看门店位置。 */
  openStoreMap() {
    const store = this.data.store
    if (!store) return
    wx.openLocation({
      latitude: store.latitude,
      longitude: store.longitude,
      name: store.name,
      address: store.address || '',
      scale: 17
    })
  },

  // ---------- 定位权限引导 ----------

  /** 打开设置页；用户开启位置权限后自动重新定位。 */
  openSetting() {
    const self = this
    wx.openSetting({
      success: function (res) {
        if (res.authSetting && res.authSetting['scope.userLocation']) {
          self.locateAndLoad(false)
        }
      }
    })
  },

  retryLocate() {
    this.locateAndLoad(false)
  },

  retryLoad() {
    this.locateAndLoad(false)
  },

  // ---------- 签到 ----------

  onTapCheckin() {
    if (this.data.submitting) return
    const state = this.data.btn.state
    if (state === 'ready' || state === 'out') {
      this.doCheckin()
    } else if (state === 'noloc') {
      if (this._loc === 'denied') this.openSetting()
      else this.locateAndLoad(false)
    } else if (state === 'done') {
      util.toast('今日已在本店签到，明天再来')
    } else if (state === 'closed') {
      util.toast('本店签到活动已关闭')
    }
  },

  /** 重新获取实时高精度定位并提交签到（不使用进入页面时的坐标）。 */
  doCheckin() {
    const self = this
    const storeId = this.data.store.id
    this.setData({ submitting: true })
    location
      .get(true)
      .then(function (coords) {
        self._loc = 'ok'
        self._locMessage = ''
        self._locatedAt = Date.now()
        return request
          .post('/api/mp/checkin', {
            store_id: storeId,
            latitude: coords.latitude,
            longitude: coords.longitude,
            accuracy: coords.accuracy
          })
          .then(function (res) {
            self.setData({ submitting: false })
            self.showResult(res)
            // 用本次实时坐标刷新门店数据（积分、次数、今日是否已签到）
            return self.loadStores(coords)
          })
      })
      .catch(function (err) {
        self.setData({ submitting: false })
        if (err && err.isLocationError) {
          self._loc = err.denied ? 'denied' : 'failed'
          self._locMessage = err.message
          self.render()
          if (!err.denied) util.toast(err.message)
        } else {
          util.toast((err && err.message) || '签到失败，请重试')
        }
      })
  },

  /** 展示签到结果弹层。res 为 /api/mp/checkin 的响应。 */
  showResult(res) {
    if (res.success) {
      this.setData({
        result: {
          success: true,
          points: res.points_awarded,
          count: res.checkin_count,
          balance: res.balance
        },
        displayPoints: 0
      })
      wx.vibrateShort({ type: 'medium' })
      this.rollPoints(res.points_awarded)
      return
    }
    const store = this.data.store
    const outOfRange = res.code === 'OUT_OF_RANGE'
    this.setData({
      result: {
        success: false,
        title: outOfRange ? '不在签到范围内' : res.message || '签到失败',
        desc: outOfRange
          ? '距门店约 ' + util.formatDistance(res.distance_m) + '，需在 ' + (store ? store.radius : 0) + ' 米范围内'
          : '',
        guide: FAIL_GUIDES[res.code] || '请稍后重试',
        showMap: outOfRange
      }
    })
  },

  /** 积分数字滚动动画：约 0.8 秒从 0 滚到 target。 */
  rollPoints(target) {
    const self = this
    this.stopRolling()
    if (!target || target <= 0) {
      this.setData({ displayPoints: target || 0 })
      return
    }
    const steps = Math.min(target, 20)
    let step = 0
    this._rollTimer = setInterval(function () {
      step += 1
      self.setData({ displayPoints: Math.round((target * step) / steps) })
      if (step >= steps) self.stopRolling()
    }, 40)
  },

  stopRolling() {
    if (this._rollTimer) {
      clearInterval(this._rollTimer)
      this._rollTimer = null
    }
  },

  closeResult() {
    this.stopRolling()
    this.setData({ result: null })
  },

  /** 结果弹层：去商城兑换。 */
  goMall() {
    this.closeResult()
    wx.switchTab({ url: '/pages/mall/index' })
  },

  /** 结果弹层：查看门店位置。 */
  onResultMap() {
    this.closeResult()
    this.openStoreMap()
  },

  noop() {}
})
