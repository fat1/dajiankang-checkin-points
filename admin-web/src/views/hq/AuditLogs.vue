<script setup>
// 总部 - 操作日志：按门店、关键词筛选
import { computed, onMounted } from 'vue'
import PageTable from '@/components/PageTable.vue'
import { hqApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useScopeStore } from '@/stores/scope'
import { orDash } from '@/utils/format'

const scope = useScopeStore()
// 这里的门店是页面自己的筛选项，不跟随顶部门店切换器
const table = useTablePage({
  fetcher: hqApi.auditLogs,
  defaults: { store_id: '', keyword: '' },
  numberKeys: ['store_id'],
  scoped: false,
})

onMounted(() => {
  if (!scope.stores.length) scope.loadStores().catch(() => {})
})

const storeNames = computed(() => Object.fromEntries(scope.stores.map((store) => [store.id, store.name])))
const ACTOR_TEXT = { admin: '管理员', member: '会员' }

function storeName(id) {
  if (id === null || id === undefined) return '-'
  return storeNames.value[id] || `门店 #${id}（已删除）`
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">操作日志</h1>
        <p class="page-desc">记录后台与小程序的关键操作，便于追溯</p>
      </div>
    </div>

    <PageTable :state="table">
      <template #filters>
        <el-form-item label="门店">
          <el-select v-model="table.filters.store_id" placeholder="全部门店" clearable filterable @change="table.search()">
            <el-option v-for="store in scope.stores" :key="store.id" :value="store.id" :label="store.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="table.filters.keyword" placeholder="操作 / 操作人 / 对象" clearable @clear="table.search()" />
        </el-form-item>
      </template>

      <el-table :data="table.items">
        <el-table-column prop="created_at" label="时间" width="170" />
        <el-table-column label="操作人" min-width="150">
          <template #default="{ row }">
            <span class="actor">{{ orDash(row.actor_name) }}</span>
            <el-tag size="small" :type="row.actor_type === 'admin' ? 'primary' : 'info'" class="actor-tag">
              {{ ACTOR_TEXT[row.actor_type] || row.actor_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="action" label="操作" min-width="150" />
        <el-table-column label="门店" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">{{ storeName(row.store_id) }}</template>
        </el-table-column>
        <el-table-column label="对象" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">{{ orDash(row.target) }}</template>
        </el-table-column>
        <el-table-column label="详情" min-width="220">
          <template #default="{ row }">
            <el-popover v-if="row.detail" placement="left" :width="420" trigger="click">
              <template #reference>
                <span class="detail-text">{{ row.detail }}</span>
              </template>
              <pre class="detail-pre">{{ row.detail }}</pre>
            </el-popover>
            <span v-else class="text-2">-</span>
          </template>
        </el-table-column>
        <el-table-column label="IP" width="140">
          <template #default="{ row }">{{ orDash(row.ip) }}</template>
        </el-table-column>
        <template #empty><el-empty description="暂无操作日志" :image-size="80" /></template>
      </el-table>
    </PageTable>
  </div>
</template>

<style scoped>
.actor {
  font-weight: 500;
}

.actor-tag {
  margin-left: 8px;
}

.detail-text {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--c-text-2);
  cursor: pointer;
}

.detail-text:hover {
  color: var(--c-primary);
}

.detail-pre {
  margin: 0;
  max-height: 320px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
  font-size: 12px;
  line-height: 1.6;
}
</style>
