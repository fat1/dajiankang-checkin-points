// 图表文字统一出口。
// 项目规范：图表内的文字（标题、坐标轴名、图例）使用英文，集中在此文件，便于日后整体切换语言。
// 门店名、礼品名等数据本身不在此处，保持原样。
export const chartLabels = {
  // 系列 / 图例
  checkins: 'Check-ins',
  members: 'Members',
  pointsIssued: 'Points Issued',
  pointsConsumed: 'Points Consumed',
  giftsRedeemed: 'Gifts Redeemed',

  // 坐标轴
  date: 'Date',
  period: 'Period',
  store: 'Store',
  count: 'Count',
  points: 'Points',

  // 标题
  trendTitle: 'Check-in Trend (Last 30 Days)',
  compareCheckinsTitle: 'Check-ins by Store',
  comparePointsTitle: 'Points Issued vs. Consumed by Store',
  compareRedeemedTitle: 'Gifts Redeemed by Store',
  reportTitle: {
    day: 'Daily Report',
    week: 'Weekly Report',
    month: 'Monthly Report',
    year: 'Yearly Report',
  },
}
