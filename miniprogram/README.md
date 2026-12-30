# 大健康多门店签到积分兑换系统 - 微信小程序（用户端）

微信原生小程序，无第三方依赖、无需 npm 构建。

## 导入运行

1. 先启动后端（在 `backend` 目录）：`uvicorn app.main:app --reload`，默认监听 `http://127.0.0.1:8000`。
2. 打开微信开发者工具 -> 导入项目 -> 目录选择本目录 `miniprogram`，AppID 选「测试号」或保持 `touristappid`（游客模式）。
3. `project.config.json` 已关闭 urlCheck（等同于勾选「详情 -> 本地设置 -> 不校验合法域名」），可直接请求本机 HTTP 地址。

## 配置（config.js）

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `baseUrl` | `http://127.0.0.1:8000` | 后端地址，不带结尾斜杠。真机调试时改成电脑的局域网 IP |
| `devCode` | `tester01` | 开发模式登录码。非空时登录请求发送它而不是 `wx.login` 的 code，保证每次都是同一个测试用户；换一个值就是另一个用户 |

`devCode` 只在后端未配置 `WECHAT_APPID`（开发模式，code 直接当 openid）时有意义。

## 用模拟定位测试签到

1. 在管理后台建好门店，记下门店的经纬度（GCJ-02）与签到半径。
2. 开发者工具中首次进入签到页会弹出位置授权，点「允许」。
3. 在模拟器工具栏打开位置模拟（不同版本入口不同：模拟器顶部的定位图标，或「工具 -> 模拟位置」），填入门店的纬度、经度，下拉刷新签到页，应显示「已在签到范围内」，点击圆形按钮完成签到。
4. 把模拟坐标改到门店范围外再点击签到，应弹出「距门店约 N 米，需在 M 米范围内」。
5. 测试权限引导：在模拟器「清缓存 -> 清除授权数据」后重新进入，授权弹窗点「拒绝」，页面会出现权限引导卡片与「去开启位置权限」按钮。

说明：点击签到时会重新调用 `wx.getLocation` 取高精度实时坐标。微信对该接口有频率限制，开发版/体验版 30 秒内重复调用可能直接失败，此时页面提示「定位调用过于频繁」，稍等再试即可。

## 目录结构

```
miniprogram/
  app.js / app.json / app.wxss      全局入口、路由与设计变量
  config.js                         baseUrl、devCode
  custom-tab-bar/                   自定义底部标签栏
  components/list-status/           列表状态（骨架、空状态、加载中、失败重试）
  components/store-picker/          门店选择底部弹层
  utils/request.js                  请求封装（静默登录、401 重登重试、上传）
  utils/stores.js                   门店全局状态（当前门店，签到页与商城页共用）
  utils/location.js                 定位封装（区分拒绝授权与其他失败）
  utils/listPage.js                 分页列表公共逻辑
  utils/icons.js                    全部 SVG 图标（data URI）
  utils/util.js                     格式化等工具
  pages/checkin  签到（首页）       pages/mall     积分商城
  pages/mine     我的               pages/gift     礼品详情
  pages/orders   兑换订单           pages/ledger   积分明细
  pages/checkins 签到记录           pages/profile  完善资料
```

## 上线前清单

- [ ] `config.js`：把 `devCode` 置为空字符串，否则所有用户都会登录成同一个账号。
- [ ] `config.js`：把 `baseUrl` 改为已备案的 HTTPS 域名。
- [ ] `project.config.json`：把 `appid` 换成正式 AppID；后端配置 `WECHAT_APPID` 与密钥。
- [ ] 小程序后台「开发管理 -> 服务器域名」：把后端域名同时加入 request、uploadFile、downloadFile 合法域名（礼品图片、头像也走这个域名）。
- [ ] 小程序后台「开发管理 -> 接口设置」：申请开通 `wx.getLocation` 接口权限（需要说明使用场景，审核通过后才能在正式版调用）。
- [ ] 小程序后台「设置 -> 服务内容声明 -> 用户隐私保护指引」：声明收集位置信息、头像、昵称、手机号（如启用）的用途；未声明时相关接口在正式版会被禁用。
- [ ] 手机号绑定（`open-type="getPhoneNumber"`）仅对已完成认证的非个人主体（企业等）开放，且按次计费；未认证前请在管理后台保持「手机号授权」关闭。
- [ ] 用真机分别在 iOS 与 Android 上走一遍：授权定位、签到、拒绝授权后的引导、兑换、核销码展示。
