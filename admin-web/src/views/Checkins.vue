<script setup>
// 签到记录：筛选、导出、打印（打印时只输出表格）
import PageTable from '@/components/PageTable.vue'
import { checkinApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useAuthStore } from '@/stores/auth'
import { CHECKIN_STATUS, distanceText, orDash, toOptions } from '@/utils/format'

const auth = useAuthStore()
const statusOptions = toOptions(CHECKIN_STATUS)
const table = useTablePage({
  fetcher: checkinApi.list,
  exporter: checkinApi.export,
  defaults: { start_date: '', end_date: '', keyword: '', status: '' },
})
</script>

<template>
  <div class="page">
    <div class="page-head no-print">
      <div>
        <h1 class="page-title">签到记录</h1>
        <p class="page-desc">包含签到成功与失败的全部记录；打印输出当前页表格，可先调整每页条数</p>
      </div>
    </div>

    <PageTable :state="table" printable>
      <template #filters>
        <el-form-item label="签到日期">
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
        <el-form-item label="状态">
          <el-select v-model="table.filters.status" placeholder="全部" clearable @change="table.search()">
            <el-option v-for="option in statusOptions" :key="option.value" v-bind="option" />
          </el-select>
        </el-form-item>
      </template>

      <el-table :data="table.items">
        <el-table-column label="用户" min-width="150">
          <template #default="{ row }">
            <p class="cell-main">{{ row.nickname || '未设置昵称' }}</p>
            <p class="cell-sub">{{ orDash(row.phone) }}</p>
          </template>
        </el-table-column>
        <el-table-column v-if="auth.isHq" prop="store_name" label="门店" min-width="140" show-overflow-tooltip />
        <el-table-column prop="created_at" label="签到时间" width="170" />
        <el-table-column label="经纬度" width="190">
          <template #default="{ row }">
            <span class="num">{{ row.longitude.toFixed(6) }}, {{ row.latitude.toFixed(6) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="距门店距离" width="110" align="right">
          <template #default="{ row }"><span class="num">{{ distanceText(row.distance_m) }}</span></template>
        </el-table-column>
        <el-table-column label="获赠积分" width="100" align="right">
          <template #default="{ row }">
            <span v-if="row.points" class="num text-success">+{{ row.points }}</span>
            <span v-else class="text-2">-</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="CHECKIN_STATUS[row.status]?.type">{{ CHECKIN_STATUS[row.status]?.text || row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="失败原因" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ orDash(row.fail_reason) }}</template>
        </el-table-column>
        <template #empty><el-empty description="暂无签到记录" :image-size="80" /></template>
      </el-table>
    </PageTable>
  </div>
</template>

<style scoped>
.cell-main {
  margin: 0;
  font-weight: 500;
}

.cell-sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}
</style>
