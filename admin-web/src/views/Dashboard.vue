<script setup>
// 数据看板：指标卡片、近 30 天趋势、热门礼品；总管理员查看全部门店时附带各门店对比
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Calendar, Coin, Location, Present, Refresh, Tickets, TrendCharts, User } from '@element-plus/icons-vue'
import BaseChart from '@/components/BaseChart.vue'
import { statsApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useScopeStore } from '@/stores/scope'
import { chartLabels } from '@/chartLabels'
import { barSeries, cartesianOption, lineSeries } from '@/utils/chart'
import { formatNumber } from '@/utils/format'

const router = useRouter()
const auth = useAuthStore()
const scope = useScopeStore()

const loading = ref(false)
const overview = ref({})
const trend = ref([])
const hotGifts = ref([])
const compare = ref([])

// 总管理员且选择「全部门店」时才展示门店对比
const showCompare = computed(() => auth.isHq && scope.storeId == null)
const scopeName = computed(() => {
  if (!auth.isHq) return auth.user?.store_name || '本门店'
  return scope.currentStore?.name || '全部门店'
})

const metrics = computed(() => [
  { key: 'today_checkin_members', label: '今日签到人数', icon: User, tone: 'primary' },
  { key: 'month_checkin_members', label: '本月签到人数', icon: Calendar, tone: 'primary' },
  { key: 'total_checkins', label: '累计签到次数', icon: Location, tone: 'blue' },
  { key: 'points_issued', label: '累计发放积分', icon: Coin, tone: 'blue' },
  { key: 'points_consumed', label: '累计消耗积分', icon: TrendCharts, tone: 'amber' },
  { key: 'gifts_redeemed', label: '累计兑换礼品数', icon: Present, tone: 'amber' },
  { key: 'pending_orders', label: '待核销订单', icon: Tickets, tone: 'danger', link: '/orders?status=pending' },
])

let requestSeq = 0
async function load() {
  const seq = ++requestSeq
  loading.value = true
  try {
    const [overviewData, trendData, giftData, compareData] = await Promise.all([
      statsApi.overview(),
      statsApi.trend(30),
      statsApi.hotGifts(),
      showCompare.value ? statsApi.storeCompare() : Promise.resolve([]),
    ])
    if (seq !== requestSeq) return
    overview.value = overviewData
    trend.value = trendData
    hotGifts.value = giftData
    compare.value = compareData
  } catch {
    // 提示已统一弹出
  } finally {
    if (seq === requestSeq) loading.value = false
  }
}

watch(() => scope.activeStoreId, load, { immediate: true })

const trendOption = computed(() =>
  cartesianOption({
    title: chartLabels.trendTitle,
    categories: trend.value.map((row) => row.date.slice(5)),
    xName: chartLabels.date,
    yName: chartLabels.count,
    series: [
      lineSeries(chartLabels.checkins, trend.value.map((row) => row.checkins), true),
      lineSeries(chartLabels.members, trend.value.map((row) => row.members)),
    ],
  }),
)

const hotGiftMax = computed(() => Math.max(1, ...hotGifts.value.map((gift) => gift.count)))

const storeNames = computed(() => compare.value.map((row) => row.store_name))
const compareOptions = computed(() => [
  cartesianOption({
    title: chartLabels.compareCheckinsTitle,
    categories: storeNames.value,
    xName: chartLabels.store,
    yName: chartLabels.count,
    series: [barSeries(chartLabels.checkins, compare.value.map((row) => row.total_checkins))],
  }),
  cartesianOption({
    title: chartLabels.comparePointsTitle,
    categories: storeNames.value,
    xName: chartLabels.store,
    yName: chartLabels.points,
    series: [
      barSeries(chartLabels.pointsIssued, compare.value.map((row) => row.points_issued)),
      barSeries(chartLabels.pointsConsumed, compare.value.map((row) => row.points_consumed)),
    ],
  }),
  cartesianOption({
    title: chartLabels.compareRedeemedTitle,
    categories: storeNames.value,
    xName: chartLabels.store,
    yName: chartLabels.count,
    series: [{ ...barSeries(chartLabels.giftsRedeemed, compare.value.map((row) => row.gifts_redeemed)), color: '#F5A524' }],
  }),
])
</script>

<template>
  <div v-loading="loading" class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">数据看板</h1>
        <p class="page-desc">当前数据范围：{{ scopeName }}</p>
      </div>
      <el-button :icon="Refresh" @click="load">刷新</el-button>
    </div>

    <div class="metric-grid">
      <div
        v-for="metric in metrics"
        :key="metric.key"
        class="metric-card"
        :class="{ clickable: metric.link }"
        @click="metric.link && router.push(metric.link)"
      >
        <span class="metric-icon" :class="`tone-${metric.tone}`">
          <el-icon :size="22"><component :is="metric.icon" /></el-icon>
        </span>
        <div class="metric-body">
          <p class="metric-label">{{ metric.label }}</p>
          <p class="metric-value num">{{ formatNumber(overview[metric.key]) }}</p>
        </div>
        <span v-if="metric.link" class="metric-link">去处理</span>
      </div>
    </div>

    <div class="chart-row">
      <el-card shadow="never" class="trend-card">
        <h2 class="card-title">近 30 天签到趋势</h2>
        <p class="card-sub">每日成功签到次数与签到人数</p>
        <BaseChart :option="trendOption" height="340px" class="chart" />
      </el-card>

      <el-card shadow="never" class="hot-card">
        <h2 class="card-title">热门兑换礼品</h2>
        <p class="card-sub">按兑换数量排行（不含已作废订单）</p>
        <ol v-if="hotGifts.length" class="hot-list">
          <li v-for="(gift, index) in hotGifts" :key="gift.gift_name + index" class="hot-item">
            <span class="hot-rank" :class="{ top: index < 3 }">{{ index + 1 }}</span>
            <div class="hot-main">
              <div class="hot-line">
                <span class="hot-name" :title="gift.gift_name">{{ gift.gift_name }}</span>
                <span class="hot-count num">{{ formatNumber(gift.count) }} 件</span>
              </div>
              <div class="hot-bar"><span :style="{ width: `${(gift.count / hotGiftMax) * 100}%` }" /></div>
              <span class="hot-points num">消耗 {{ formatNumber(gift.points) }} 积分</span>
            </div>
          </li>
        </ol>
        <el-empty v-else description="暂无兑换记录" :image-size="80" />
      </el-card>
    </div>

    <el-card v-if="showCompare" shadow="never">
      <h2 class="card-title">各门店对比</h2>
      <p class="card-sub">累计签到次数、积分发放与消耗、礼品兑换数量</p>
      <div v-if="compare.length" class="compare-grid">
        <BaseChart v-for="(option, index) in compareOptions" :key="index" :option="option" height="300px" />
      </div>
      <el-empty v-else description="暂无门店数据" :image-size="80" />
    </el-card>
  </div>
</template>

<style scoped>
.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 16px;
}

.metric-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px;
  background: var(--c-card);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  transition: transform 0.15s ease, border-color 0.15s ease;
}

.metric-card.clickable {
  cursor: pointer;
}

.metric-card.clickable:hover {
  transform: translateY(-2px);
  border-color: var(--c-primary);
}

.metric-icon {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 46px;
  border-radius: 12px;
}

.tone-primary {
  background: var(--c-primary-soft);
  color: var(--c-primary);
}

.tone-blue {
  background: #eaf2ff;
  color: #4c8df6;
}

.tone-amber {
  background: #fef4e2;
  color: #d98a0b;
}

.tone-danger {
  background: #fdecec;
  color: var(--c-danger);
}

.metric-label {
  margin: 0;
  font-size: 13px;
  color: var(--c-text-2);
}

.metric-value {
  margin: 4px 0 0;
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
}

.metric-link {
  position: absolute;
  top: 12px;
  right: 14px;
  font-size: 12px;
  color: var(--c-primary);
}

.chart-row {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr);
  gap: var(--gap);
}

.chart {
  margin-top: 16px;
}

.hot-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 18px 0 0;
  padding: 0;
  list-style: none;
  max-height: 340px;
  overflow: auto;
}

.hot-item {
  display: flex;
  gap: 12px;
}

.hot-rank {
  flex: none;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: var(--c-bg);
  color: var(--c-text-2);
  font-size: 12px;
  font-weight: 600;
  line-height: 24px;
  text-align: center;
}

.hot-rank.top {
  background: var(--c-primary);
  color: #fff;
}

.hot-main {
  flex: 1;
  min-width: 0;
}

.hot-line {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}

.hot-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}

.hot-count {
  flex: none;
  font-weight: 600;
}

.hot-bar {
  height: 6px;
  margin: 6px 0 4px;
  border-radius: 3px;
  background: var(--c-bg);
  overflow: hidden;
}

.hot-bar span {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: var(--c-primary);
}

.hot-points {
  font-size: 12px;
  color: var(--c-text-2);
}

.compare-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 24px 32px;
  margin-top: 20px;
}

@media (max-width: 1100px) {
  .chart-row {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 767px) {
  .metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }
  .metric-card {
    padding: 14px;
    gap: 10px;
  }
  .metric-icon {
    width: 38px;
    height: 38px;
  }
  .metric-value {
    font-size: 20px;
  }
  .compare-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
