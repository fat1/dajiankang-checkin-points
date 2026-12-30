/**
 * 全部图标与插画：内联 SVG 转成 data URI，供 <image src> 使用，不依赖任何图片文件。
 * 线性风格，24x24 视口。用法：icons.get('gift', '#12A594')
 */

const BASE64_CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'

/** 把纯 ASCII 字符串编码为 base64（小程序逻辑层没有 btoa）。 */
function base64(text) {
  let output = ''
  for (let i = 0; i < text.length; i += 3) {
    const a = text.charCodeAt(i)
    const hasB = i + 1 < text.length
    const hasC = i + 2 < text.length
    const b = hasB ? text.charCodeAt(i + 1) : 0
    const c = hasC ? text.charCodeAt(i + 2) : 0
    const chunk = (a << 16) | (b << 8) | c
    output += BASE64_CHARS.charAt((chunk >> 18) & 63)
    output += BASE64_CHARS.charAt((chunk >> 12) & 63)
    output += hasB ? BASE64_CHARS.charAt((chunk >> 6) & 63) : '='
    output += hasC ? BASE64_CHARS.charAt(chunk & 63) : '='
  }
  return output
}

function toDataUri(svg) {
  return 'data:image/svg+xml;base64,' + base64(svg)
}

// 线性图标的内部图形（描边颜色由外层 <svg> 的 stroke 决定）
const SHAPES = {
  // 标签栏：签到（日历 + 对勾）
  checkin: '<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M8 3v4M16 3v4M3.5 10h17M9 15l2.2 2.2L15.5 13"/>',
  // 标签栏：商城（礼盒）
  gift: '<rect x="3.5" y="8" width="17" height="4.5" rx="1.2"/><path d="M5 12.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19v-6.5M12 8v12.5M12 8C10.5 8 8 7.2 8 5.2 8 3.2 11 3 12 8zM12 8c1.5 0 4-.8 4-2.8C16 3.2 13 3 12 8z"/>',
  // 标签栏：我的
  user: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c.8-3.8 3.8-6 7.5-6s6.7 2.2 7.5 6"/>',
  pin: '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
  chevronRight: '<path d="M9 5l7 7-7 7"/>',
  chevronDown: '<path d="M5 9l7 7 7-7"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.4v.2"/>',
  // 积分（圆 + 星）
  coin: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5l1.4 2.9 3.1.4-2.3 2.2.6 3.1-2.8-1.5-2.8 1.5.6-3.1-2.3-2.2 3.1-.4z"/>',
  // 兑换订单（小票）
  order: '<path d="M6 3.5h12v17l-2.5-1.6-2 1.6-1.5-1.6-1.5 1.6-2-1.6L6 20.5zM9 8.5h6M9 12.5h6"/>',
  // 积分明细（列表）
  list: '<path d="M8 6.5h12M8 12h12M8 17.5h12M4 6.5h.2M4 12h.2M4 17.5h.2"/>',
  // 签到记录（时钟）
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  // 完善资料（铅笔）
  edit: '<path d="M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4"/>',
  store: '<path d="M4 9.5l1.2-5h13.6l1.2 5M4 9.5a2.7 2.7 0 0 0 5.3 0 2.7 2.7 0 0 0 5.4 0 2.7 2.7 0 0 0 5.3 0M5.5 12v8h13v-8M10 20v-4.5h4V20"/>',
  phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18h2"/>',
  navigate: '<path d="M20.5 3.5l-7 17-2.6-7.4-7.4-2.6z"/>',
  camera: '<path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2l1.5-2.5h6L16.5 7h2A1.5 1.5 0 0 1 20 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5z"/><circle cx="12" cy="12.5" r="3.2"/>',
  // 定位中（准星）
  target: '<circle cx="12" cy="12" r="6.5"/><circle cx="12" cy="12" r="1.6"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/>'
}

const cache = {}

/**
 * 取线性图标的 data URI。
 * 参数 name：SHAPES 中的图标名；color：描边颜色，默认正文色；strokeWidth：线宽，默认 1.8。
 */
function get(name, color, strokeWidth) {
  const stroke = color || '#1F2A37'
  const width = strokeWidth || 1.8
  const key = name + '|' + stroke + '|' + width
  if (!cache[key]) {
    const shape = SHAPES[name] || ''
    cache[key] = toDataUri(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="' + stroke +
      '" stroke-width="' + width + '" stroke-linecap="round" stroke-linejoin="round">' + shape + '</svg>'
    )
  }
  return cache[key]
}

// 空状态插画：一个打开的空盒子
const empty = toDataUri(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 130" fill="none" stroke-linecap="round" stroke-linejoin="round">' +
  '<ellipse cx="80" cy="114" rx="52" ry="7" fill="#E7EBF0"/>' +
  '<path d="M38 56l42 16 42-16v38a4 4 0 0 1-2.6 3.7L82 111a6 6 0 0 1-4 0l-37.400-13.300A4 4 0 0 1 38 94z" fill="#FFFFFF" stroke="#B9C3CE" stroke-width="2.5"/>' +
  '<path d="M38 56l42-15 42 15-42 16z" fill="#E8F7F4" stroke="#B9C3CE" stroke-width="2.5"/>' +
  '<path d="M80 72v39" stroke="#B9C3CE" stroke-width="2.5"/>' +
  '<path d="M38 56L26 70l42 16 12-14M122 56l12 14-42 16-12-14" fill="#FFFFFF" stroke="#B9C3CE" stroke-width="2.5"/>' +
  '<path d="M80 12v14M58 18l5 11M102 18l-5 11" stroke="#12A594" stroke-width="3"/>' +
  '</svg>'
)

// 默认头像：浅底圆形 + 人像
const avatar = toDataUri(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" fill="none" stroke-linecap="round" stroke-linejoin="round">' +
  '<rect width="96" height="96" fill="#E8F7F4"/>' +
  '<circle cx="48" cy="38" r="15" stroke="#12A594" stroke-width="4"/>' +
  '<path d="M20 82c3.500-15 14.500-23 28-23s24.500 8 28 23" stroke="#12A594" stroke-width="4"/>' +
  '</svg>'
)

// 礼品无图时的占位图
const giftPlaceholder = toDataUri(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" fill="none" stroke="#9ED9D0" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">' +
  '<rect width="200" height="200" fill="#E8F7F4" stroke="none"/>' +
  '<rect x="58" y="86" width="84" height="20" rx="5"/>' +
  '<path d="M66 106v36a6 6 0 0 0 6 6h56a6 6 0 0 0 6-6v-36M100 86v62M100 86c-8 0-22-4-22-15 0-11 17-12 22 15zM100 86c8 0 22-4 22-15 0-11-17-12-22 15z"/>' +
  '</svg>'
)

module.exports = {
  get: get,
  empty: empty,
  avatar: avatar,
  giftPlaceholder: giftPlaceholder
}
