<script setup>
// 会员管理：搜索、导出，点击行查看会员档案
import { ref } from 'vue'
import PageTable from '@/components/PageTable.vue'
import MemberDrawer from '@/components/MemberDrawer.vue'
import { memberApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useAuthStore } from '@/stores/auth'
import { formatNumber, orDash } from '@/utils/format'

const auth = useAuthStore()
const table = useTablePage({
  fetcher: memberApi.list,
  exporter: memberApi.export,
  defaults: { keyword: '' },
})

const drawerVisible = ref(false)
const currentMemberId = ref(null)

function openMember(row) {
  currentMemberId.value = row.member_id
  drawerVisible.value = true
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">会员管理</h1>
        <p class="page-desc">每行是会员在某家门店的积分账户，点击任意一行查看会员档案</p>
      </div>
    </div>

    <PageTable :state="table">
      <template #filters>
        <el-form-item label="关键词">
          <el-input v-model="table.filters.keyword" placeholder="昵称 / 手机号" clearable @clear="table.search()" />
        </el-form-item>
      </template>

      <el-table :data="table.items" class="is-clickable" @row-click="openMember">
        <el-table-column label="会员" min-width="200">
          <template #default="{ row }">
            <div class="member-cell">
              <el-avatar :size="36" :src="row.avatar_url || undefined">{{ (row.nickname || '会').slice(0, 1) }}</el-avatar>
              <div>
                <p class="member-name">{{ row.nickname || '未设置昵称' }}</p>
                <p class="member-id">ID {{ row.member_id }}</p>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="手机号" width="140">
          <template #default="{ row }">{{ orDash(row.phone) }}</template>
        </el-table-column>
        <el-table-column v-if="auth.isHq" prop="store_name" label="门店" min-width="150" show-overflow-tooltip />
        <el-table-column label="剩余积分" width="120" align="right">
          <template #default="{ row }"><span class="num points">{{ formatNumber(row.points) }}</span></template>
        </el-table-column>
        <el-table-column label="累计签到" width="110" align="right">
          <template #default="{ row }"><span class="num">{{ row.checkin_count }} 次</span></template>
        </el-table-column>
        <el-table-column label="首次签到" width="170">
          <template #default="{ row }">{{ orDash(row.first_checkin_at) }}</template>
        </el-table-column>
        <el-table-column label="最近签到" width="170">
          <template #default="{ row }">{{ orDash(row.last_checkin_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click.stop="openMember(row)">档案</el-button>
          </template>
        </el-table-column>
        <template #empty><el-empty description="暂无会员" :image-size="80" /></template>
      </el-table>
    </PageTable>

    <MemberDrawer v-model="drawerVisible" :member-id="currentMemberId" />
  </div>
</template>

<style scoped>
.member-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.member-cell :deep(.el-avatar) {
  flex: none;
  background: var(--c-primary);
}

.member-name {
  margin: 0;
  font-weight: 500;
}

.member-id {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}

.points {
  font-weight: 600;
  color: var(--c-primary-dark);
}
</style>
