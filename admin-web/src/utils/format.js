// 展示用的格式化函数与枚举文案

/** 千分位数字；空值显示 0。 */
export function formatNumber(value) {
  return Number(value || 0).toLocaleString('zh-CN')
}

/** 空值显示为短横线。 */
export function orDash(value) {
  return value === null || value === undefined || value === '' ? '-' : value
}

/** 次数上限：0 表示不限。 */
export function limitText(value) {
  return Number(value) === 0 ? '不限' : `${value} 次`
}

/** 距离（米）取整显示。 */
export function distanceText(value) {
  if (value === null || value === undefined) return '-'
  return value >= 1000 ? `${(value / 1000).toFixed(2)} km` : `${Math.round(value)} m`
}

/** 带正负号的积分变动。 */
export function deltaText(value) {
  return value > 0 ? `+${formatNumber(value)}` : formatNumber(value)
}

/** 生效规则的一句话描述。 */
export function ruleSummary(rule) {
  if (!rule) return '-'
  return `签到半径 ${rule.radius_m} 米、单次签到 ${rule.points_per_checkin} 积分、每日上限 ${limitText(rule.daily_limit)}、每周上限 ${limitText(rule.weekly_limit)}`
}

export const CHECKIN_STATUS = {
  success: { text: '成功', type: 'success' },
  failed: { text: '失败', type: 'danger' },
}

export const LEDGER_TYPE = {
  checkin: { text: '签到', type: 'success' },
  redeem: { text: '兑换', type: 'warning' },
  refund: { text: '作废退回', type: 'primary' },
  expire: { text: '过期', type: 'info' },
}

export const ORDER_STATUS = {
  pending: { text: '待核销', type: 'warning' },
  verified: { text: '已核销', type: 'success' },
  void: { text: '已作废', type: 'info' },
}

export const ROLE_TEXT = { hq: '总管理员', store: '门店管理员' }

/** 把枚举对象转成下拉选项。 */
export function toOptions(dict) {
  return Object.entries(dict).map(([value, item]) => ({ value, label: item.text }))
}
