<script setup>
// 总部 - 账号管理：列表、新增、重置密码、启用/停用、删除
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable.vue'
import { hqApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useAuthStore } from '@/stores/auth'
import { useScopeStore } from '@/stores/scope'
import { ROLE_TEXT, orDash } from '@/utils/format'

const auth = useAuthStore()
const scope = useScopeStore()
const table = useTablePage({ fetcher: hqApi.accounts, paginated: false, scoped: false })

onMounted(() => {
  // 新增账号需要门店下拉选项
  if (!scope.stores.length) scope.loadStores().catch(() => {})
})

// ---- 新增 ----
const drawerVisible = ref(false)
const saving = ref(false)
const formRef = ref()
const form = reactive({ username: '', password: '', role: 'store', store_id: null })
const rules = {
  username: [
    { required: true, message: '请输入账号', trigger: 'blur' },
    { min: 3, max: 50, message: '账号长度为 3-50 位', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入初始密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度为 6-64 位', trigger: 'blur' },
  ],
  store_id: [{ required: true, type: 'number', message: '请选择所属门店', trigger: 'change' }],
}

function openCreate() {
  Object.assign(form, { username: '', password: '', role: 'store', store_id: null })
  drawerVisible.value = true
}

async function submit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    await hqApi.createAccount({
      username: form.username.trim(),
      password: form.password,
      role: form.role,
      store_id: form.role === 'store' ? form.store_id : null,
    })
    ElMessage.success('账号已创建')
    drawerVisible.value = false
    table.reload()
  } catch {
    // 提示已统一弹出
  } finally {
    saving.value = false
  }
}

// ---- 行操作 ----
async function resetPassword(row) {
  let password
  try {
    const result = await ElMessageBox.prompt(`为账号「${row.username}」设置新密码（6-64 位）`, '重置密码', {
      inputType: 'password',
      inputPlaceholder: '请输入新密码',
      inputPattern: /^.{6,64}$/,
      inputErrorMessage: '密码长度为 6-64 位',
      confirmButtonText: '确认重置',
    })
    password = result.value
  } catch {
    return
  }
  try {
    await hqApi.updateAccount(row.id, { password })
    ElMessage.success('密码已重置')
  } catch {
    // 提示已统一弹出
  }
}

async function toggleEnabled(row, enabled) {
  if (!enabled) {
    try {
      await ElMessageBox.confirm(`停用后账号「${row.username}」将无法登录后台。确定停用吗？`, '停用账号', {
        type: 'warning',
        confirmButtonText: '确认停用',
      })
    } catch {
      return
    }
  }
  row.enabledLoading = true
  try {
    await hqApi.updateAccount(row.id, { enabled })
    row.enabled = enabled
    ElMessage.success(enabled ? '账号已启用' : '账号已停用')
  } catch {
    // 提示已统一弹出
  } finally {
    row.enabledLoading = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除账号「${row.username}」？删除后不可恢复。`, '删除账号', {
      type: 'error',
      confirmButtonText: '确认删除',
      confirmButtonClass: 'el-button--danger',
    })
  } catch {
    return
  }
  try {
    await hqApi.deleteAccount(row.id)
    ElMessage.success('账号已删除')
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
        <h1 class="page-title">账号管理</h1>
        <p class="page-desc">管理总部与各门店的后台登录账号</p>
      </div>
    </div>

    <PageTable :state="table">
      <template #toolbar-left>
        <span class="text-2">共 {{ table.total }} 个账号</span>
      </template>
      <template #toolbar>
        <el-button type="primary" :icon="Plus" @click="openCreate">新增账号</el-button>
      </template>

      <el-table :data="table.items">
        <el-table-column label="账号" min-width="180">
          <template #default="{ row }">
            <span class="username">{{ row.username }}</span>
            <el-tag v-if="row.id === auth.user?.id" size="small" class="self-tag">当前账号</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="角色" width="130">
          <template #default="{ row }">
            <el-tag :type="row.role === 'hq' ? 'primary' : 'info'">{{ ROLE_TEXT[row.role] || row.role }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="所属门店" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">{{ row.role === 'hq' ? '全部门店' : orDash(row.store_name) }}</template>
        </el-table-column>
        <el-table-column label="启用" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              :model-value="row.enabled"
              :loading="row.enabledLoading"
              :disabled="row.id === auth.user?.id"
              @change="(value) => toggleEnabled(row, value)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="resetPassword(row)">重置密码</el-button>
            <el-button type="danger" link :disabled="row.id === auth.user?.id" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty><el-empty description="暂无账号" :image-size="80" /></template>
      </el-table>
    </PageTable>

    <el-drawer v-model="drawerVisible" title="新增账号" size="440px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="角色" prop="role">
          <el-radio-group v-model="form.role">
            <el-radio-button value="store">门店管理员</el-radio-button>
            <el-radio-button value="hq">总管理员</el-radio-button>
          </el-radio-group>
          <p class="role-tip">
            {{ form.role === 'hq' ? '总管理员可查看全部门店数据并管理门店、账号与全局规则。' : '门店管理员只能查看和管理所属门店的数据。' }}
          </p>
        </el-form-item>
        <el-form-item v-if="form.role === 'store'" label="所属门店" prop="store_id">
          <el-select v-model="form.store_id" filterable placeholder="请选择门店" style="width: 100%">
            <el-option v-for="store in scope.stores" :key="store.id" :value="store.id" :label="store.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="账号" prop="username">
          <el-input v-model="form.username" maxlength="50" placeholder="3-50 位，用于登录" autocomplete="off" />
        </el-form-item>
        <el-form-item label="初始密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            maxlength="64"
            placeholder="6-64 位"
            autocomplete="new-password"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">创建账号</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.username {
  font-weight: 500;
}

.self-tag {
  margin-left: 8px;
}

.role-tip {
  width: 100%;
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--c-text-2);
}
</style>
