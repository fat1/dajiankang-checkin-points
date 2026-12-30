/**
 * 门店全局状态：签到页与商城页共用同一个「当前门店」。
 * state 同时挂在 getApp().globalData.storeState 上。
 */
const request = require('./request')

const state = {
  stores: [], // 最近一次拉取的门店列表（有坐标时按距离由近到远）
  currentId: null, // 当前选中的门店 id
  coords: null, // 最近一次成功定位的坐标，仅用于门店列表排序与距离展示
  loaded: false, // 是否已成功拉取过门店列表
  manual: false // 用户是否手动切换过门店（手动选择后不再自动跳到最近门店）
}

/**
 * 拉取门店列表。
 * 参数 coords：{ latitude, longitude }，可为空（为空时沿用上一次坐标，仍没有则不带距离）。
 * 返回 Promise<门店数组>。
 */
function fetch(coords) {
  if (coords) state.coords = { latitude: coords.latitude, longitude: coords.longitude }
  const params = state.coords
    ? { latitude: state.coords.latitude, longitude: state.coords.longitude }
    : {}
  return request.get('/api/mp/stores', params).then(function (list) {
    state.stores = Array.isArray(list) ? list : []
    state.loaded = true
    const exists = state.stores.some(function (item) {
      return item.id === state.currentId
    })
    // 未手动选择过、或原门店已不在列表中时，默认选中第一家（即最近的门店）
    if (!exists || !state.manual) {
      state.currentId = state.stores.length ? state.stores[0].id : null
      if (!exists) state.manual = false
    }
    return state.stores
  })
}

/** 返回当前选中的门店对象，没有则返回 null。 */
function current() {
  for (let i = 0; i < state.stores.length; i++) {
    if (state.stores[i].id === state.currentId) return state.stores[i]
  }
  return null
}

/** 手动切换当前门店。 */
function setCurrent(id) {
  state.currentId = id
  state.manual = true
}

module.exports = {
  state: state,
  fetch: fetch,
  current: current,
  setCurrent: setCurrent
}
