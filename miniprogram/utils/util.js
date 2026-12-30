/** 通用工具函数。 */
const config = require('../config')

/** 距离（米）转展示文案：小于 1 公里显示「N 米」，否则显示「N.N 公里」。 */
function formatDistance(meters) {
  if (meters === null || meters === undefined) return ''
  if (meters < 1000) return Math.round(meters) + ' 米'
  return (meters / 1000).toFixed(1) + ' 公里'
}

/** 把后端返回的相对图片地址（/uploads/xxx）拼成完整地址；空值返回空字符串。 */
function fullUrl(path) {
  if (!path) return ''
  if (/^(https?:)?\/\//.test(path) || path.indexOf('data:') === 0) return path
  return config.baseUrl + (path.charAt(0) === '/' ? path : '/' + path)
}

/** 时间 'YYYY-MM-DD HH:MM:SS' 截到分钟；空值返回空字符串。 */
function shortTime(value) {
  return value ? String(value).slice(0, 16) : ''
}

/** 核销码按 4-4 分组展示，如 '1234 5678'。 */
function formatCode(code) {
  const text = String(code || '')
  return text.replace(/(.{4})(?=.)/g, '$1 ')
}

/** 手机号脱敏：138****1234。 */
function maskPhone(phone) {
  const text = String(phone || '')
  if (text.length < 7) return text
  return text.slice(0, 3) + '****' + text.slice(-4)
}

/** 轻提示（无图标，可显示两行文字）。 */
function toast(title) {
  wx.showToast({ title: title || '操作失败', icon: 'none', duration: 2500 })
}

/** 同步自定义标签栏的选中态。 */
function syncTabBar(page, index) {
  if (typeof page.getTabBar === 'function') {
    const tabBar = page.getTabBar()
    if (tabBar) tabBar.setData({ selected: index })
  }
}

module.exports = {
  formatDistance: formatDistance,
  fullUrl: fullUrl,
  shortTime: shortTime,
  formatCode: formatCode,
  maskPhone: maskPhone,
  toast: toast,
  syncTabBar: syncTabBar
}
