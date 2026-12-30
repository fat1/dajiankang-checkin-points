const request = require('./utils/request')
const stores = require('./utils/stores')

App({
  globalData: {
    // 当前登录会员（登录成功或保存资料后更新）
    member: null,
    // 门店全局状态：门店列表、当前选中门店、最近一次定位坐标（签到页与商城页共用）
    storeState: stores.state
  },

  onLaunch() {
    // 启动时静默登录；失败不打断，后续请求会自动再次登录
    request.login().catch(() => {})
  }
})
