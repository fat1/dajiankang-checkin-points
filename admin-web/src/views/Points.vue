<script setup>
// 积分流水：筛选、发放/扣减合计、导出
import { computed } from 'vue'
import PageTable from '@/components/PageTable.vue'
import { pointApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useAuthStore } from '@/stores/auth'
import { LEDGER_TYPE, deltaText, formatNumber, orDash, toOptions } from '@/utils/format'

const auth = useAuthStore()
const typeOptions = toOptions(LEDGER_TYPE)
const table = useTablePage({
  fetcher: pointApi.list,
  exporter: pointApi.export,
  defaults: { type: '', start_date: '', end_date: '', keyword: '' },
})

const summary = computed(() => table.raw?.summary || { increase: 0, decrease: 0 })
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">积分流水</h1>
        <p class="page-desc">签到发放、兑换扣减、作废退回与过期的全部积分变动</p>
      </div>
    </div>

    <PageTable :state="table">
      <template #filters>
        <el-form-item label="类型">
          <el-select v-model="table.filters.type" placeholder="全部" clearable @change="table.search()">
            <el-option v-for="option in typeOptions" :key="option.value" v-bind="option" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期">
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
        <el-form-item label="关键词">
          <el-input v-model="table.filters.keyword" placeholder="昵称 / 手机号" clearable @clear="table.search()" />
        </el-form-item>
      </template>

      <template #toolbar-left>
        <div class="summary">
          <span class="summary-item">
            <span class="summary-label">发放合计</span>
            <span class="summary-value num text-success">+{{ formatNumber(summary.increase) }}</span>
          </span>
          <span class="summary-item">
            <span class="summary-label">扣减合计</span>
            <span class="summary-value num text-danger">-{{ formatNumber(summary.decrease) }}</span>
          </span>
          <span class="text-2">当前筛选条件下共 {{ table.total }} 条</span>
        </div>
      </template>

      <el-table :data="table.items">
        <el-table-column prop="created_at" label="时间" width="170" />
        <el-table-column label="用户" min-width="150">
          <template #default="{ row }">
            <p class="cell-main">{{ row.nickname || '未设置昵称' }}</p>
            <p class="cell-sub">{{ orDash(row.phone) }}</p>
          </template>
        </el-table-column>
        <el-table-column v-if="auth.isHq" prop="store_name" label="门店" min-width="140" show-overflow-tooltip />
        <el-table-column label="类型" width="110">
          <template #default="{ row }">
            <el-tag :type="LEDGER_TYPE[row.type]?.type">{{ LEDGER_TYPE[row.type]?.text || row.type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="变动积分" width="120" align="right">
          <template #default="{ row }">
            <span class="num delta" :class="row.delta > 0 ? 'text-success' : 'text-danger'">{{ deltaText(row.delta) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="变动后余额" width="120" align="right">
          <template #default="{ row }"><span class="num">{{ formatNumber(row.balance_after) }}</span></template>
        </el-table-column>
        <el-table-column label="备注" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">{{ orDash(row.remark) }}</template>
        </el-table-column>
        <template #empty><el-empty description="暂无积分流水" :image-size="80" /></template>
      </el-table>
    </PageTable>
  </div>
</template>

<style scoped>
.summary {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 16px;
}

.summary-item {
  display: inline-flex;
  align-items: baseline;
  gap: 10px;
  padding: 8px 16px;
  border-radius: var(--radius-ctl);
  background: var(--c-bg);
}

.summary-label {
  font-size: 13px;
  color: var(--c-text-2);
}

.summary-value {
  font-size: 18px;
  font-weight: 700;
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

.delta {
  font-weight: 600;
}
</style>
