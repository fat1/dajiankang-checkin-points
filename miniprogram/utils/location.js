/**
 * 定位封装。
 * get(highAccuracy) 成功返回 { latitude, longitude, accuracy }；
 * 失败 reject { isLocationError: true, denied: 是否为用户拒绝授权, message }。
 */

function locationError(denied, message) {
  return { isLocationError: true, denied: denied, message: message }
}

function failMessage(errMsg) {
  if (/频繁|frequent/i.test(errMsg)) return '定位调用过于频繁，请约 30 秒后重试'
  return '获取定位失败，请确认手机已开启定位服务并允许微信使用位置信息'
}

// 微信限制 getLocation 30 秒内只有第一次真正定位：正式版会返回同一结果，
// 开发版/体验版直接报错。这里对报错的情况做同样处理：复用 30 秒内的那次定位结果。
const REUSE_WINDOW_MS = 30 * 1000
let lastFix = null // { latitude, longitude, accuracy, time }

function get(highAccuracy) {
  return new Promise(function (resolve, reject) {
    const options = {
      type: 'gcj02',
      success: function (res) {
        lastFix = { latitude: res.latitude, longitude: res.longitude, accuracy: res.accuracy, time: Date.now() }
        resolve({ latitude: res.latitude, longitude: res.longitude, accuracy: res.accuracy })
      },
      fail: function (err) {
        const errMsg = (err && err.errMsg) || ''
        if (/频繁|frequent/i.test(errMsg) && lastFix && Date.now() - lastFix.time < REUSE_WINDOW_MS) {
          resolve({ latitude: lastFix.latitude, longitude: lastFix.longitude, accuracy: lastFix.accuracy })
          return
        }
        if (/auth deny|auth denied|authorize/i.test(errMsg)) {
          reject(locationError(true, '未授权位置信息'))
          return
        }
        // 报错文案不明确时，再查一次授权状态确认是否为用户拒绝
        wx.getSetting({
          success: function (setting) {
            const denied = setting.authSetting['scope.userLocation'] === false
            reject(locationError(denied, denied ? '未授权位置信息' : failMessage(errMsg)))
          },
          fail: function () {
            reject(locationError(false, failMessage(errMsg)))
          }
        })
      }
    }
    if (highAccuracy) {
      options.isHighAccuracy = true
      options.highAccuracyExpireTime = 5000
    }
    wx.getLocation(options)
  })
}

module.exports = { get: get }
