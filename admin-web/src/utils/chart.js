// 图表通用样式（颜色与 tokens.css 保持一致；图表文字来自 chartLabels.js）

export const chartColors = {
  primary: '#12A594',
  blue: '#4C8DF6',
  amber: '#F5A524',
  text: '#1F2A37',
  text2: '#6B7785',
  border: '#E7EBF0',
}

export const chartPalette = [chartColors.primary, chartColors.blue, chartColors.amber]

/**
 * 直角坐标系图表的公共配置。
 * @param {object} options title 标题；categories 类目；xName/yName 坐标轴名；series 系列数组
 */
export function cartesianOption({ title, categories, xName, yName, series, rotate = 0 }) {
  return {
    color: chartPalette,
    title: {
      text: title,
      left: 0,
      top: 0,
      textStyle: { fontSize: 14, fontWeight: 600, color: chartColors.text },
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: series.some((item) => item.type === 'bar') ? 'shadow' : 'line' },
      borderColor: chartColors.border,
      textStyle: { color: chartColors.text, fontSize: 12 },
    },
    legend: {
      right: 0,
      top: 0,
      icon: 'roundRect',
      itemWidth: 12,
      itemHeight: 8,
      textStyle: { color: chartColors.text2 },
    },
    grid: { left: 8, right: 48, top: 56, bottom: 8, containLabel: true },
    xAxis: {
      type: 'category',
      name: xName,
      nameTextStyle: { color: chartColors.text2 },
      data: categories,
      axisLine: { lineStyle: { color: chartColors.border } },
      axisTick: { show: false },
      axisLabel: { color: chartColors.text2, rotate, hideOverlap: true },
    },
    yAxis: {
      type: 'value',
      name: yName,
      minInterval: 1,
      nameTextStyle: { color: chartColors.text2, align: 'left' },
      axisLabel: { color: chartColors.text2 },
      splitLine: { lineStyle: { color: chartColors.border, type: 'dashed' } },
    },
    series,
  }
}

/** 柱状系列。 */
export function barSeries(name, data) {
  return { name, type: 'bar', data, barMaxWidth: 28, itemStyle: { borderRadius: [4, 4, 0, 0] } }
}

/** 平滑折线系列；area 为 true 时带浅色面积。 */
export function lineSeries(name, data, area = false) {
  return {
    name,
    type: 'line',
    data,
    smooth: true,
    showSymbol: false,
    lineStyle: { width: 2.5 },
    ...(area ? { areaStyle: { opacity: 0.12 } } : {}),
  }
}
