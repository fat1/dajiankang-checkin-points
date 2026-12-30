const icons = require('../utils/icons')

const COLOR = '#6B7785'
const ACTIVE_COLOR = '#12A594'

function tab(pagePath, text, iconName) {
  return {
    pagePath: pagePath,
    text: text,
    icon: icons.get(iconName, COLOR),
    activeIcon: icons.get(iconName, ACTIVE_COLOR, 2)
  }
}

// 自定义底部标签栏；各标签页在 onShow 中通过 getTabBar().setData({ selected }) 同步选中态
Component({
  data: {
    selected: 0,
    list: [
      tab('/pages/checkin/index', '签到', 'checkin'),
      tab('/pages/mall/index', '商城', 'gift'),
      tab('/pages/mine/index', '我的', 'user')
    ]
  },

  methods: {
    onSwitch(event) {
      const index = event.currentTarget.dataset.index
      if (index === this.data.selected) return
      wx.switchTab({ url: this.data.list[index].pagePath })
    }
  }
})
