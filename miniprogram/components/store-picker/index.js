const icons = require('../../utils/icons')

// 门店选择底部弹层。stores 项：{ id, name, address, distanceText, points }
Component({
  properties: {
    show: { type: Boolean, value: false },
    stores: { type: Array, value: [] },
    currentId: { type: Number, value: 0 }
  },

  data: {
    checkIcon: icons.get('check', '#12A594', 2.4),
    closeIcon: icons.get('close', '#6B7785')
  },

  methods: {
    onSelect(event) {
      this.triggerEvent('select', { id: event.currentTarget.dataset.id })
    },

    onClose() {
      this.triggerEvent('close')
    },

    noop() {}
  }
})
