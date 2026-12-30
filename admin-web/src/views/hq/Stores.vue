<script setup>
// 总部 - 门店管理：列表、新增/编辑（复用门店表单与地图）、系统权限开关、删除、批量修改规则
import { reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { EditPen, Plus } from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable.vue'
import StoreForm from '@/components/StoreForm.vue'
import { hqApi, storeApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useScopeStore } from '@/stores/scope'
import { limitText } from '@/utils/format'

const scope = useScopeStore()
const table = useTablePage({ fetcher: hqApi.stores, paginated: false, scoped: false })

/** 列表变化后同步刷新顶部门店切换器。 */
function refresh() {
  table.reload()
  scope.loadStores().catch(() => {})
}

// ---- 新增 / 编辑 ----
const drawerVisible = ref(false)
const saving = ref(false)
const editing = ref(null)
const storeFormRef = ref()

function openCreate() {
  editing.value = null
  drawerVisible.value = true
}

function openEdit(row) {
  editing.value = row
  drawerVisible.value = true
}

async function save(payload) {
  saving.value = true
  try {
    if (editing.value) await storeApi.update(payload, editing.value.id)
    else await hqApi.createStore(payload)
    ElMessage.success(editing.value ? '门店已保存' : '门店已新增')
    drawerVisible.value = false
    refresh()
  } catch {
    // 提示已统一弹出
  } finally {
    saving.value = false
  }
}

// ---- 系统权限 / 删除 ----
async function toggleAccess(row, enabled) {
  if (!enabled) {
    try {
      await ElMessageBox.confirm(
        `关闭后「${row.name}」的门店账号将无法登录，小程序也不再展示该门店。确定关闭吗？`,
        '关闭系统权限',
        { type: 'warning', confirmButtonText: '确认关闭' },
      )
    } catch {
      return
    }
  }
  row.accessLoading = true
  try {
    await hqApi.setStoreAccess(row.id, enabled)
    row.enabled = enabled
    ElMessage.success(enabled ? '已开启系统权限' : '已关闭系统权限')
    scope.loadStores().catch(() => {})
  } catch {
    // 提示已统一弹出
  } finally {
    row.accessLoading = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除门店「${row.name}」？删除后该门店的全部账号将被停用，历史数据保留但门店不可恢复。`,
      '删除门店',
      { type: 'error', confirmButtonText: '确认删除', confirmButtonClass: 'el-button--danger' },
    )
  } catch {
    return
  }
  try {
    await hqApi.deleteStore(row.id)
    ElMessage.success('门店已删除')
    refresh()
  } catch {
    // 提示已统一弹出
  }
}

// ---- 批量修改规则 ----
const KEEP = 'keep'
const selection = ref([])
const batchVisible = ref(false)
const batchSaving = ref(false)
const batch = reactive({ radius_m: null, points_per_checkin: null, daily_limit: null, weekly_limit: null, checkin_enabled: KEEP })

function openBatch() {
  Object.assign(batch, { radius_m: null, points_per_checkin: null, daily_limit: null, weekly_limit: null, checkin_enabled: KEEP })
  batchVisible.value = true
}

async function submitBatch() {
  // 留空的字段不提交，即不修改
  const payload = { store_ids: selection.value.map((store) => store.id) }
  for (const key of ['radius_m', 'points_per_checkin', 'daily_limit', 'weekly_limit']) {
    if (batch[key] !== null && batch[key] !== undefined) payload[key] = batch[key]
  }
  if (batch.checkin_enabled !== KEEP) payload.checkin_enabled = batch.checkin_enabled === 'on'
  if (Object.keys(payload).length === 1) {
    ElMessage.warning('请至少填写一项要修改的规则')
    return
  }
  batchSaving.value = true
  try {
    const result = await hqApi.batchRules(payload)
    ElMessage.success(`已更新 ${result.updated} 家门店的规则`)
    batchVisible.value = false
    refresh()
  } catch {
    // 提示已统一弹出
  } finally {
    batchSaving.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">门店管理</h1>
        <p class="page-desc">管理全部门店的信息、签到规则与系统使用权限</p>
      </div>
    </div>

    <PageTable :state="table">
      <template #toolbar-left>
        <span class="text-2">
          共 {{ table.total }} 家门店<template v-if="selection.length">，已选 {{ selection.length }} 家</template>
        </span>
      </template>
      <template #toolbar>
        <el-button :icon="EditPen" :disabled="!selection.length" @click="openBatch">批量修改规则</el-button>
        <el-button type="primary" :icon="Plus" @click="openCreate">新增门店</el-button>
      </template>

      <el-table :data="table.items" row-key="id" @selection-change="(rows) => (selection = rows)">
        <el-table-column type="selection" width="48" />
        <el-table-column label="门店" min-width="220">
          <template #default="{ row }">
            <p class="cell-main">{{ row.name }}</p>
            <p class="cell-sub">{{ row.address || '未填写地址' }}<template v-if="row.phone"> · {{ row.phone }}</template></p>
          </template>
        </el-table-column>
        <el-table-column label="生效规则" min-width="280">
          <template #default="{ row }">
            <div class="rule-tags">
              <el-tag type="info" size="small">半径 {{ row.effective_rule.radius_m }} 米</el-tag>
              <el-tag type="info" size="small">单次 {{ row.effective_rule.points_per_checkin }} 积分</el-tag>
              <el-tag type="info" size="small">每日 {{ limitText(row.effective_rule.daily_limit) }}</el-tag>
              <el-tag type="info" size="small">每周 {{ limitText(row.effective_rule.weekly_limit) }}</el-tag>
            </div>
            <p class="cell-sub">{{ row.rule_mode === 'global' ? '来源：全局统一规则' : '来源：门店自定义' }}</p>
          </template>
        </el-table-column>
        <el-table-column label="签到活动" width="100">
          <template #default="{ row }">
            <el-tag :type="row.checkin_enabled ? 'success' : 'info'">{{ row.checkin_enabled ? '已开启' : '已关闭' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="系统权限" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              :model-value="row.enabled"
              :loading="row.accessLoading"
              @change="(value) => toggleAccess(row, value)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
            <el-button type="danger" link @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty><el-empty description="暂无门店，点击右上角新增" :image-size="80" /></template>
      </el-table>
    </PageTable>

    <el-drawer v-model="drawerVisible" :title="editing ? `编辑门店 - ${editing.name}` : '新增门店'" size="640px" destroy-on-close>
      <StoreForm ref="storeFormRef" :store="editing" stacked @submit="save" />
      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="storeFormRef.submit()">保存</el-button>
      </template>
    </el-drawer>

    <el-dialog v-model="batchVisible" title="批量修改规则" width="520px" :close-on-click-modal="false">
      <el-alert type="info" :closable="false" show-icon class="batch-alert">
        <template #title>将修改已选的 {{ selection.length }} 家门店。留空的字段不修改；上限填 0 表示不限。</template>
      </el-alert>
      <el-form label-width="130px" class="batch-form">
        <el-form-item label="签到半径（米）">
          <el-input-number v-model="batch.radius_m" :min="10" :max="5000" :precision="0" :value-on-clear="null" placeholder="不修改" />
        </el-form-item>
        <el-form-item label="单次签到积分">
          <el-input-number v-model="batch.points_per_checkin" :min="0" :max="100000" :precision="0" :value-on-clear="null" placeholder="不修改" />
        </el-form-item>
        <el-form-item label="每日签到上限">
          <el-input-number v-model="batch.daily_limit" :min="0" :max="100" :precision="0" :value-on-clear="null" placeholder="不修改" />
        </el-form-item>
        <el-form-item label="每周签到上限">
          <el-input-number v-model="batch.weekly_limit" :min="0" :max="700" :precision="0" :value-on-clear="null" placeholder="不修改" />
        </el-form-item>
        <el-form-item label="签到活动">
          <el-radio-group v-model="batch.checkin_enabled">
            <el-radio-button :value="KEEP">不修改</el-radio-button>
            <el-radio-button value="on">开启</el-radio-button>
            <el-radio-button value="off">关闭</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchVisible = false">取消</el-button>
        <el-button type="primary" :loading="batchSaving" @click="submitBatch">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.cell-main {
  margin: 0;
  font-weight: 500;
}

.cell-sub {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}

.rule-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.batch-alert {
  margin-bottom: 20px;
}

.batch-form :deep(.el-input-number) {
  width: 180px;
}
</style>
