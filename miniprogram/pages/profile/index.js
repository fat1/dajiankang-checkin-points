const request = require('../../utils/request')
const util = require('../../utils/util')
const icons = require('../../utils/icons')

Page({
  data: {
    icons: {
      camera: icons.get('camera', '#FFFFFF')
    },
    loading: true,
    loadError: '',
    // 头像：avatarShow 用于展示（本地临时路径或完整地址），avatarUrl 为后端相对路径
    avatarShow: icons.avatar,
    avatarUrl: '',
    nickname: '',
    phone: '',
    phoneText: '',
    phoneEnabled: false,
    uploading: false,
    binding: false,
    saving: false
  },

  onLoad() {
    this.load()
  },

  /** 加载会员资料与公开配置（是否开启手机号绑定）。 */
  load() {
    const self = this
    this.setData({ loading: true, loadError: '' })
    // 配置加载失败不影响资料编辑，按未开启处理
    request.get('/api/mp/config').then(
      function (res) {
        self.setData({ phoneEnabled: !!res.phone_auth_enabled })
      },
      function () {}
    )
    return request.get('/api/mp/me/summary').then(
      function (res) {
        self.applyMember(res.member || {})
        self.setData({ loading: false })
      },
      function (err) {
        self.setData({ loading: false, loadError: (err && err.message) || '加载失败，请重试' })
      }
    )
  },

  /** 把会员资料同步到页面与全局状态。 */
  applyMember(member) {
    const app = getApp()
    if (app && app.globalData) app.globalData.member = member
    this.setData({
      avatarShow: util.fullUrl(member.avatar_url) || icons.avatar,
      avatarUrl: member.avatar_url || '',
      nickname: member.nickname || '',
      phone: member.phone || '',
      phoneText: util.maskPhone(member.phone)
    })
  },

  /** 选择头像后立即上传到后端，保存时再写入资料。 */
  onChooseAvatar(event) {
    const self = this
    const tempPath = event.detail && event.detail.avatarUrl
    if (!tempPath || this.data.uploading) return
    const previous = this.data.avatarShow
    this.setData({ avatarShow: tempPath, uploading: true })
    request.upload(tempPath).then(
      function (res) {
        self.setData({ avatarUrl: res.url, uploading: false })
      },
      function (err) {
        self.setData({ avatarShow: previous, uploading: false })
        util.toast((err && err.message) || '头像上传失败，请重试')
      }
    )
  },

  onAvatarError() {
    this.setData({ avatarShow: icons.avatar })
  },

  /** 手机号快速验证组件回调：把 code 发给后端换取手机号。 */
  onGetPhone(event) {
    const self = this
    const code = event.detail && event.detail.code
    if (!code) {
      // 用户拒绝，或当前小程序主体不具备手机号能力
      util.toast('未获取到手机号授权')
      return
    }
    if (this.data.binding) return
    this.setData({ binding: true })
    request.post('/api/mp/me/phone', { code: code }).then(
      function (member) {
        const app = getApp()
        if (app && app.globalData) app.globalData.member = member
        self.setData({ binding: false, phone: member.phone || '', phoneText: util.maskPhone(member.phone) })
        util.toast('手机号绑定成功')
      },
      function (err) {
        self.setData({ binding: false })
        util.toast((err && err.message) || '绑定失败，请重试')
      }
    )
  },

  /** 表单提交：保存昵称与头像。 */
  onSubmit(event) {
    const self = this
    if (this.data.saving) return
    if (this.data.uploading) {
      util.toast('头像上传中，请稍候')
      return
    }
    const nickname = String((event.detail.value && event.detail.value.nickname) || '').trim()
    if (!nickname) {
      util.toast('请填写昵称')
      return
    }
    const body = { nickname: nickname }
    if (this.data.avatarUrl) body.avatar_url = this.data.avatarUrl
    this.setData({ saving: true })
    request.put('/api/mp/me', body).then(
      function (member) {
        const app = getApp()
        if (app && app.globalData) app.globalData.member = member
        wx.showToast({ title: '保存成功', icon: 'success', duration: 1200 })
        // 保持按钮禁用直到返回上一页，防止重复提交
        setTimeout(function () {
          wx.navigateBack({
            fail: function () {
              self.setData({ saving: false })
            }
          })
        }, 1000)
      },
      function (err) {
        self.setData({ saving: false })
        util.toast((err && err.message) || '保存失败，请重试')
      }
    )
  }
})
