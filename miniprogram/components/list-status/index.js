const icons = require('../../utils/icons')

// 列表状态展示：首屏骨架 / 加载失败 / 空状态 / 加载中 / 没有更多
Component({
  properties: {
    // 首屏加载中（显示骨架）
    first: { type: Boolean, value: false },
    // 骨架形态：list（行）或 grid（双列卡片）
    skeleton: { type: String, value: 'list' },
    // 加载中（加载更多）
    loading: { type: Boolean, value: false },
    // 已全部加载
    finished: { type: Boolean, value: false },
    // 列表为空
    empty: { type: Boolean, value: false },
    emptyText: { type: String, value: '暂无数据' },
    // 失败提示，非空时显示重试
    error: { type: String, value: '' }
  },

  data: {
    emptyIcon: icons.empty,
    rows: [0, 1, 2, 3]
  },

  methods: {
    onRetry() {
      this.triggerEvent('retry')
    }
  }
})
