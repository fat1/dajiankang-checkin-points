/**
 * 网络请求封装：自动携带令牌、静默登录、401 自动重新登录并重试一次。
 * 并发请求时登录只会触发一次（共用同一个 loginPromise）。
 */
const config = require('../config')

const TOKEN_KEY = 'dj_token'
const NETWORK_ERROR = '网络连接失败，请检查网络后重试'

let token = ''
try {
  token = wx.getStorageSync(TOKEN_KEY) || ''
} catch (e) {
  token = ''
}

let loginPromise = null

/** 构造统一的错误对象：{ statusCode, message } */
function makeError(statusCode, message) {
  return { statusCode: statusCode, message: message }
}

/** 从后端响应体中取出错误提示（422 时 detail 为数组，取第一项 msg）。 */
function parseDetail(body, statusCode) {
  const detail = body && body.detail
  if (typeof detail === 'string' && detail) return detail
  if (Array.isArray(detail) && detail.length && detail[0] && detail[0].msg) {
    return String(detail[0].msg)
  }
  return '请求失败（' + statusCode + '）'
}

/** 去掉值为 undefined / null / 空字符串 的查询参数，避免被序列化成 "undefined"。 */
function cleanParams(data) {
  const result = {}
  Object.keys(data || {}).forEach(function (key) {
    const value = data[key]
    if (value !== undefined && value !== null && value !== '') result[key] = value
  })
  return result
}

function saveToken(value) {
  token = value || ''
  try {
    if (token) wx.setStorageSync(TOKEN_KEY, token)
    else wx.removeStorageSync(TOKEN_KEY)
  } catch (e) {
    // 存储失败不影响本次会话
  }
}

/** 发起一次原始请求，不做登录与重试。 */
function rawRequest(options, authToken) {
  return new Promise(function (resolve, reject) {
    const header = { 'content-type': 'application/json' }
    if (authToken) header.Authorization = 'Bearer ' + authToken
    const method = options.method || 'GET'
    wx.request({
      url: config.baseUrl + options.url,
      method: method,
      data: method === 'GET' ? cleanParams(options.data) : options.data || {},
      header: header,
      timeout: 15000,
      success: function (res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data)
        } else {
          reject(makeError(res.statusCode, parseDetail(res.data, res.statusCode)))
        }
      },
      fail: function () {
        reject(makeError(0, NETWORK_ERROR))
      }
    })
  })
}

/** 取登录 code：配置了 devCode 时直接使用（开发模式），否则调用 wx.login。 */
function getLoginCode() {
  return new Promise(function (resolve, reject) {
    if (config.devCode) {
      resolve(config.devCode)
      return
    }
    wx.login({
      success: function (res) {
        if (res.code) resolve(res.code)
        else reject(makeError(0, '微信登录失败，请稍后重试'))
      },
      fail: function () {
        reject(makeError(0, '微信登录失败，请稍后重试'))
      }
    })
  })
}

/** 静默登录。并发调用时复用同一个进行中的登录。 */
function login() {
  if (loginPromise) return loginPromise
  loginPromise = getLoginCode()
    .then(function (code) {
      return rawRequest({ url: '/api/mp/auth/login', method: 'POST', data: { code: code } }, '')
    })
    .then(
      function (data) {
        saveToken(data.token)
        const app = getApp()
        if (app && app.globalData) app.globalData.member = data.member
        loginPromise = null
        return data
      },
      function (err) {
        loginPromise = null
        throw err
      }
    )
  return loginPromise
}

/**
 * 带登录态执行一次操作；遇到 401 时重新登录并重试一次。
 * send(authToken) 需返回 Promise，失败时 reject { statusCode, message }。
 */
function withAuth(send) {
  const ready = token ? Promise.resolve() : login()
  return ready.then(function () {
    const usedToken = token
    return send(usedToken).catch(function (err) {
      if (err.statusCode !== 401) throw err
      // 只有当前令牌仍是本次请求所用的令牌时才作废；否则说明别的请求已经重新登录过
      if (token === usedToken) saveToken('')
      const relogin = token ? Promise.resolve() : login()
      return relogin.then(function () {
        return send(token)
      })
    })
  })
}

/** 通用请求：options = { url, method, data } */
function request(options) {
  return withAuth(function (authToken) {
    return rawRequest(options, authToken)
  })
}

function get(url, data) {
  return request({ url: url, method: 'GET', data: data })
}

function post(url, data) {
  return request({ url: url, method: 'POST', data: data })
}

function put(url, data) {
  return request({ url: url, method: 'PUT', data: data })
}

/** 上传图片到 /api/mp/upload，返回 { url: '/uploads/xxx' }。 */
function upload(filePath) {
  return withAuth(function (authToken) {
    return new Promise(function (resolve, reject) {
      wx.uploadFile({
        url: config.baseUrl + '/api/mp/upload',
        filePath: filePath,
        name: 'file',
        header: { Authorization: 'Bearer ' + authToken },
        timeout: 30000,
        success: function (res) {
          let body = null
          try {
            body = JSON.parse(res.data)
          } catch (e) {
            body = null
          }
          if (res.statusCode >= 200 && res.statusCode < 300 && body && body.url) {
            resolve(body)
          } else {
            reject(makeError(res.statusCode, parseDetail(body, res.statusCode)))
          }
        },
        fail: function () {
          reject(makeError(0, NETWORK_ERROR))
        }
      })
    })
  })
}

module.exports = {
  login: login,
  request: request,
  get: get,
  post: post,
  put: put,
  upload: upload
}
