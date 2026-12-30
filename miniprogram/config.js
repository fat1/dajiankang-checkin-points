/**
 * 小程序全局配置。
 *
 * baseUrl：后端服务地址（不带结尾斜杠）。本地调试默认指向本机后端。
 * devCode：开发模式登录码。后端未配置微信凭据时会把登录 code 直接当作 openid，
 *          而开发者工具里 wx.login 每次返回不同的 code，会导致每次都是新用户；
 *          因此 devCode 非空时，登录请求发送 devCode 而不是 wx.login 的 code。
 *
 * 【上线前必须修改】
 *   1. 把 devCode 置为空字符串 ''，否则所有用户都会登录成同一个测试账号；
 *   2. 把 baseUrl 改为已备案的 HTTPS 域名，并在小程序后台配置为合法域名
 *      （request、uploadFile、downloadFile 三类都要配置）。
 */
module.exports = {
  baseUrl: 'http://127.0.0.1:8000',
  devCode: 'tester01'
}
