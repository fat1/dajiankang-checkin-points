const request = require('../../utils/request')
const util = require('../../utils/util')
const icons = require('../../utils/icons')
const listPage = require('../../utils/listPage')

listPage({
  data: {
    checkIcon: icons.get('check', '#12A594', 2.4)
  },

  onLoad() {
    this.reload()
  },

  fetchPage(page, pageSize) {
    return request.get('/api/mp/checkins', { page: page, page_size: pageSize })
  },

  mapItem(record) {
    return {
      id: record.id,
      storeName: record.store_name,
      points: record.points,
      createdAt: util.shortTime(record.created_at)
    }
  }
})
