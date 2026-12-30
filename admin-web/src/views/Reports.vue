<script setup>
// 数据报表：日/周/月/年切换 + 日期区间，表格与柱状图，支持导出
import { computed } from 'vue'
import PageTable from '@/components/PageTable.vue'
import BaseChart from '@/components/BaseChart.vue'
import { statsApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { chartLabels } from '@/chartLabels'
import { barSeries, cartesianOption } from '@/utils/chart'
import { formatNumber } from '@/utils/format'

const periods = [
  { value: 'day', label: '日报' },
  { value: 'week', label: '周报' },
  { value: 'month', label: '月报' },
  { value: 'year', label: '年报' },
]

const table = useTablePage({
  fetcher: statsApi.report,
  exporter: statsApi.exportReport,
  defaults: { period: 'day', start_date: '', end_date: '' },
  paginated: false,
})

// 接口按时间倒序返回；图表按时间正序展示，日报最多取最近 60 个周期避免过密
const CHART_MAX = 60
const chartRows = computed(() => table.items.slice(0, CHART_MAX).reverse())
const chartOption = computed(() =>
  cartesianOption({
    title: chartLabels.reportTitle[table.filters.period] || chartLabels.reportTitle.day,
    categories: chartRows.value.map((row) => row.period),
    xName: chartLabels.period,
    yName: chartLabels.count,
    series: [
      barSeries(chartLabels.checkins, chartRows.value.map((row) => row.checkins)),
      barSeries(chartLabels.members, chartRows.value.map((row) => row.members)),
      barSeries(chartLabels.giftsRedeemed, chartRows.value.map((row) => row.redeemed)),
    ],
  }),
)

const totals = computed(() => {
  const sum = (key) => table.items.reduce((total, row) => total + row[key], 0)
  return {
    checkins: sum('checkins'),
    points_issued: sum('points_issued'),
    redeemed: sum('redeemed'),
    points_consumed: sum('points_consumed'),
  }
})
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">数据报表</h1>
        <p class="page-desc">不选日期时默认统计最近一年；仅列出有数据的周期</p>
      </div>
    </div>

    <PageTable :state="table">
      <template #filters>
        <el-form-item label="统计周期">
          <el-radio-group v-model="table.filters.period" @change="table.search()">
            <el-radio-button v-for="period in periods" :key="period.value" :value="period.value">
              {{ period.label }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="日期区间">
          <el-date-picker
            v-model="table.dateRange"
            type="daterange"
            value-format="YYYY-MM-DD"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            unlink-panels
            @change="table.search()"
          />
        </el-form-item>
      </template>

      <template #toolbar-left>
        <div class="totals">
          <span>签到 <b class="num">{{ formatNumber(totals.checkins) }}</b> 次</span>
          <span>发放 <b class="num">{{ formatNumber(totals.points_issued) }}</b> 积分</span>
          <span>兑换 <b class="num">{{ formatNumber(totals.redeemed) }}</b> 件</span>
          <span>消耗 <b class="num">{{ formatNumber(totals.points_consumed) }}</b> 积分</span>
        </div>
      </template>

      <div v-if="table.items.length" class="report-chart">
        <BaseChart :option="chartOption" height="340px" />
        <p v-if="table.items.length > CHART_MAX" class="chart-note">图表仅展示最近 {{ CHART_MAX }} 个周期，完整数据见下方表格或导出文件。</p>
      </div>

      <el-table :data="table.items" max-height="560">
        <el-table-column prop="period" label="周期" min-width="130" />
        <el-table-column label="签到次数" min-width="110" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.checkins) }}</span></template>
        </el-table-column>
        <el-table-column label="签到人数" min-width="110" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.members) }}</span></template>
        </el-table-column>
        <el-table-column label="发放积分" min-width="110" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.points_issued) }}</span></template>
        </el-table-column>
        <el-table-column label="兑换礼品数" min-width="110" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.redeemed) }}</span></template>
        </el-table-column>
        <el-table-column label="消耗积分" min-width="110" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.points_consumed) }}</span></template>
        </el-table-column>
        <template #empty><el-empty description="所选范围内暂无数据" :image-size="80" /></template>
      </el-table>
    </PageTable>
  </div>
</template>

<style scoped>
.totals {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 20px;
  color: var(--c-text-2);
}

.totals b {
  margin: 0 2px;
  font-size: 16px;
  color: var(--c-text);
}

.report-chart {
  margin-bottom: 20px;
}

.chart-note {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}
</style>
