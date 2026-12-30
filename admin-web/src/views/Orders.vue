<script setup>
// 兑换订单：核销码快速核销 + 状态标签页 + 列表（窄屏为卡片列表，方便店员手机操作）
import { reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { CircleCheck, Picture, Search } from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable.vue'
import { orderApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useIsMobile } from '@/composables/useIsMobile'
import { useAuthStore } from '@/stores/auth'
import { ORDER_STATUS, formatNumber, orDash } from '@/utils/format'

const CODE_LENGTH = 8

const auth = useAuthStore()
const isMobile = useIsMobile()
const table = useTablePage({
  fetcher: orderApi.list,
  exporter: orderApi.export,
  defaults: { status: '', keyword: '', start_date: '', end_date: '' },
})

const statusTabs = [
  { name: 'all', label: '全部' },
  { name: 'pending', label: '待核销' },
  { name: 'verified', label: '已核销' },
  { name: 'void', label: '已作废' },
]

function onTabChange(name) {
  table.filters.status = name === 'all' ? '' : name
  table.search()
}

// ---- 核销码快速核销 ----
const quick = reactive({ code: '', searching: false, verifying: false, order: null, message: '' })

function onCodeInput(value) {
  quick.code = value.replace(/\D/g, '').slice(0, CODE_LENGTH)
  quick.order = null
  quick.message = ''
}

async function lookupCode() {
  if (quick.code.length !== CODE_LENGTH) {
    quick.message = `请输入 ${CODE_LENGTH} 位核销码`
    return
  }
  quick.searching = true
  quick.order = null
  quick.message = ''
  try {
    // 后端 keyword 同时模糊匹配昵称/手机号，这里只取核销码完全一致的订单
    const result = await orderApi.list({ keyword: quick.code, page: 1, page_size: 50 })
    const matched = result.items.filter((order) => order.verify_code === quick.code)
    const pending = matched.find((order) => order.status === 'pending')
    if (pending) {
      quick.order = pending
    } else if (matched.length) {
      const order = matched[0]
      quick.message = `该核销码对应的订单${ORDER_STATUS[order.status]?.text || ''}（${orDash(order.handled_at)}），无需再次核销`
    } else {
      quick.message = '未找到该核销码对应的订单，请核对后重试'
    }
  } catch {
    // 提示已统一弹出
  } finally {
    quick.searching = false
  }
}

async function quickVerify() {
  quick.verifying = true
  try {
    await orderApi.verify(quick.order.id)
    ElMessage.success(`核销成功：${quick.order.gift_name}`)
    Object.assign(quick, { code: '', order: null, message: '' })
    table.reload()
  } catch {
    // 提示已统一弹出
  } finally {
    quick.verifying = false
  }
}

// ---- 列表内核销 / 作废 ----
async function verify(row) {
  try {
    await ElMessageBox.confirm(
      `确认核销「${row.gift_name}」？请确认礼品已交付给会员 ${row.nickname || row.phone || ''}。`,
      '核销订单',
      { type: 'warning', confirmButtonText: '确认核销' },
    )
  } catch {
    return
  }
  try {
    await orderApi.verify(row.id)
    ElMessage.success('核销成功')
    table.reload()
  } catch {
    // 提示已统一弹出
  }
}

async function voidOrder(row) {
  try {
    await ElMessageBox.confirm(
      `确认作废订单「${row.gift_name}」？作废后将退回 ${row.points_cost} 积分并恢复库存，且不可恢复。`,
      '作废订单',
      { type: 'error', confirmButtonText: '确认作废', confirmButtonClass: 'el-button--danger' },
    )
  } catch {
    return
  }
  try {
    await orderApi.void(row.id)
    ElMessage.success('订单已作废，积分与库存已退回')
    table.reload()
  } catch {
    // 提示已统一弹出
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">兑换订单</h1>
        <p class="page-desc">会员到店出示核销码，核对后完成核销</p>
      </div>
    </div>

    <!-- 快速核销入口 -->
    <section class="quick">
      <div class="quick-head">
        <span class="quick-icon"><el-icon :size="22"><CircleCheck /></el-icon></span>
        <div>
          <h2 class="quick-title">输入核销码</h2>
          <p class="quick-sub">输入会员出示的 {{ CODE_LENGTH }} 位核销码，查询到待核销订单后一键核销</p>
        </div>
      </div>
      <div class="quick-form">
        <el-input
          :model-value="quick.code"
          size="large"
          inputmode="numeric"
          :maxlength="CODE_LENGTH"
          placeholder="请输入核销码"
          clearable
          class="quick-input"
          @update:model-value="onCodeInput"
          @keyup.enter="lookupCode"
        />
        <el-button type="primary" size="large" :icon="Search" :loading="quick.searching" @click="lookupCode">查询</el-button>
      </div>
      <p v-if="quick.message" class="quick-message">{{ quick.message }}</p>

      <div v-if="quick.order" class="quick-result">
        <el-image v-if="quick.order.gift_image" :src="quick.order.gift_image" fit="cover" class="quick-thumb" />
        <span v-else class="quick-thumb quick-thumb--empty"><el-icon><Picture /></el-icon></span>
        <div class="quick-info">
          <p class="quick-gift">{{ quick.order.gift_name }}</p>
          <p class="quick-meta">
            会员：{{ quick.order.nickname || '未设置昵称' }}（{{ orDash(quick.order.phone) }}）
          </p>
          <p class="quick-meta">
            消耗 {{ formatNumber(quick.order.points_cost) }} 积分 · {{ quick.order.store_name }} · 兑换于 {{ quick.order.created_at }}
          </p>
          <p class="quick-meta">订单号 {{ quick.order.order_no }}</p>
        </div>
        <el-button type="primary" size="large" class="quick-btn" :loading="quick.verifying" @click="quickVerify">
          确认核销
        </el-button>
      </div>
    </section>

    <el-tabs :model-value="table.filters.status || 'all'" class="status-tabs" @tab-change="onTabChange">
      <el-tab-pane v-for="tab in statusTabs" :key="tab.name" :name="tab.name" :label="tab.label" />
    </el-tabs>

    <PageTable :state="table">
      <template #filters>
        <el-form-item label="关键词">
          <el-input
            v-model="table.filters.keyword"
            placeholder="核销码 / 订单号 / 昵称 / 手机号 / 礼品名"
            clearable
            class="keyword-input"
            @clear="table.search()"
          />
        </el-form-item>
        <el-form-item label="兑换日期">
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

      <!-- 窄屏：卡片列表 -->
      <div v-if="isMobile" class="order-cards">
        <article v-for="row in table.items" :key="row.id" class="order-card">
          <header class="order-card__head">
            <span class="order-card__gift">{{ row.gift_name }}</span>
            <el-tag :type="ORDER_STATUS[row.status]?.type" size="small">{{ ORDER_STATUS[row.status]?.text || row.status }}</el-tag>
          </header>
          <dl class="order-card__body">
            <div><dt>核销码</dt><dd class="num code">{{ row.verify_code }}</dd></div>
            <div><dt>会员</dt><dd>{{ row.nickname || '未设置昵称' }} {{ row.phone }}</dd></div>
            <div><dt>消耗积分</dt><dd class="num">{{ formatNumber(row.points_cost) }}</dd></div>
            <div v-if="auth.isHq"><dt>门店</dt><dd>{{ row.store_name }}</dd></div>
            <div><dt>兑换时间</dt><dd>{{ row.created_at }}</dd></div>
            <div v-if="row.handled_at"><dt>处理时间</dt><dd>{{ row.handled_at }}</dd></div>
            <div><dt>订单号</dt><dd class="num">{{ row.order_no }}</dd></div>
          </dl>
          <footer v-if="row.status === 'pending'" class="order-card__foot">
            <el-button type="danger" plain @click="voidOrder(row)">作废</el-button>
            <el-button type="primary" @click="verify(row)">核销</el-button>
          </footer>
        </article>
        <el-empty v-if="!table.items.length" description="暂无订单" :image-size="80" />
      </div>

      <!-- 宽屏：表格 -->
      <el-table v-else :data="table.items">
        <el-table-column label="礼品" min-width="200">
          <template #default="{ row }">
            <div class="gift-cell">
              <el-image v-if="row.gift_image" :src="row.gift_image" fit="cover" class="gift-thumb" />
              <span v-else class="gift-thumb gift-thumb--empty"><el-icon><Picture /></el-icon></span>
              <div class="gift-text">
                <p class="cell-main">{{ row.gift_name }}</p>
                <p class="cell-sub num">{{ row.order_no }}</p>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="会员" min-width="140">
          <template #default="{ row }">
            <p class="cell-main">{{ row.nickname || '未设置昵称' }}</p>
            <p class="cell-sub">{{ orDash(row.phone) }}</p>
          </template>
        </el-table-column>
        <el-table-column v-if="auth.isHq" prop="store_name" label="门店" min-width="130" show-overflow-tooltip />
        <el-table-column label="消耗积分" width="100" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.points_cost) }}</span></template>
        </el-table-column>
        <el-table-column label="核销码" width="110">
          <template #default="{ row }"><span class="num code">{{ row.verify_code }}</span></template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="ORDER_STATUS[row.status]?.type">{{ ORDER_STATUS[row.status]?.text || row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="兑换时间" width="170" />
        <el-table-column label="处理时间" width="170">
          <template #default="{ row }">{{ orDash(row.handled_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button type="primary" link @click="verify(row)">核销</el-button>
              <el-button type="danger" link @click="voidOrder(row)">作废</el-button>
            </template>
            <span v-else class="text-2">-</span>
          </template>
        </el-table-column>
        <template #empty><el-empty description="暂无订单" :image-size="80" /></template>
      </el-table>
    </PageTable>
  </div>
</template>

<style scoped>
.quick {
  padding: 24px;
  border-radius: var(--radius-card);
  background: linear-gradient(135deg, var(--c-primary) 0%, var(--c-primary-dark) 100%);
  box-shadow: var(--shadow-card);
  color: #fff;
}

.quick-head {
  display: flex;
  align-items: center;
  gap: 12px;
}

.quick-icon {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.18);
}

.quick-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.quick-sub {
  margin: 4px 0 0;
  font-size: 13px;
  opacity: 0.88;
}

.quick-form {
  display: flex;
  gap: 12px;
  margin-top: 18px;
  max-width: 520px;
}

.quick-input {
  flex: 1;
}

.quick-input :deep(.el-input__wrapper) {
  box-shadow: none;
}

.quick-input :deep(.el-input__inner) {
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 4px;
  font-variant-numeric: tabular-nums;
}

.quick-input :deep(.el-input__inner::placeholder) {
  font-size: 14px;
  font-weight: 400;
  letter-spacing: 0;
}

.quick-form .el-button {
  flex: none;
  --el-button-bg-color: #fff;
  --el-button-border-color: #fff;
  --el-button-text-color: var(--c-primary-dark);
  --el-button-hover-bg-color: var(--c-primary-soft);
  --el-button-hover-border-color: var(--c-primary-soft);
  --el-button-hover-text-color: var(--c-primary-dark);
  --el-button-active-bg-color: var(--c-primary-soft);
  --el-button-active-border-color: var(--c-primary-soft);
  --el-button-active-color: var(--c-primary-dark);
  font-weight: 600;
}

.quick-message {
  margin: 12px 0 0;
  padding: 10px 14px;
  max-width: 520px;
  border-radius: var(--radius-ctl);
  background: rgba(255, 255, 255, 0.16);
  font-size: 13px;
}

.quick-result {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
  padding: 16px;
  border-radius: var(--radius-card);
  background: #fff;
  color: var(--c-text);
}

.quick-thumb {
  flex: none;
  width: 72px;
  height: 72px;
  border-radius: var(--radius-ctl);
}

.quick-thumb--empty,
.gift-thumb--empty {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--c-bg);
  color: #b6bfca;
  font-size: 22px;
}

.quick-info {
  flex: 1;
  min-width: 0;
}

.quick-gift {
  margin: 0 0 4px;
  font-size: 17px;
  font-weight: 600;
}

.quick-meta {
  margin: 2px 0 0;
  font-size: 13px;
  color: var(--c-text-2);
  word-break: break-all;
}

.quick-btn {
  flex: none;
  min-width: 120px;
}

.status-tabs {
  margin-bottom: -8px;
}

.status-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
}

.status-tabs :deep(.el-tabs__item) {
  font-size: 15px;
}

.keyword-input {
  width: 300px !important;
}

.gift-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.gift-thumb {
  flex: none;
  width: 44px;
  height: 44px;
  border-radius: var(--radius-ctl);
}

.gift-text {
  min-width: 0;
}

.cell-main {
  margin: 0;
  font-weight: 500;
}

.cell-sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}

.code {
  font-weight: 600;
  letter-spacing: 1px;
}

.order-cards {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 120px;
}

.order-card {
  padding: 14px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-card);
}

.order-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.order-card__gift {
  font-size: 15px;
  font-weight: 600;
}

.order-card__body {
  margin: 10px 0 0;
  display: grid;
  gap: 6px;
  font-size: 13px;
}

.order-card__body > div {
  display: flex;
  gap: 12px;
}

.order-card__body dt {
  flex: none;
  width: 64px;
  color: var(--c-text-2);
}

.order-card__body dd {
  margin: 0;
  min-width: 0;
  word-break: break-all;
}

.order-card__foot {
  display: flex;
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--c-border);
}

.order-card__foot .el-button {
  flex: 1;
  height: 40px;
  margin: 0;
}

@media (max-width: 767px) {
  .quick {
    padding: 18px 16px;
  }
  .quick-result {
    flex-wrap: wrap;
  }
  .quick-info {
    flex-basis: calc(100% - 88px);
  }
  .quick-btn {
    width: 100%;
    height: 44px;
  }
  .keyword-input {
    width: 100% !important;
  }
}
</style>
