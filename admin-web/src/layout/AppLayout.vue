<script setup>
// 后台整体布局：左侧菜单（可折叠，窄屏为抽屉）+ 顶部栏（门店切换器、用户菜单）
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown, Expand, Fold, Lock, Shop, SwitchButton } from '@element-plus/icons-vue'
import { appRoutes } from '@/router'
import { authApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useScopeStore } from '@/stores/scope'
import { useIsMobile } from '@/composables/useIsMobile'
import SideMenu from './SideMenu.vue'

const COLLAPSE_KEY = 'djk_admin_menu_collapsed'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const scope = useScopeStore()
const isMobile = useIsMobile()

const collapsed = ref(localStorage.getItem(COLLAPSE_KEY) === '1')
const drawerVisible = ref(false)

function toggleMenu() {
  if (isMobile.value) {
    drawerVisible.value = true
  } else {
    collapsed.value = !collapsed.value
    localStorage.setItem(COLLAPSE_KEY, collapsed.value ? '1' : '0')
  }
}

// 窄屏下切换页面后自动收起菜单抽屉
watch(
  () => route.path,
  () => {
    drawerVisible.value = false
  },
)

// 按角色过滤并分组菜单
const menuGroups = computed(() => {
  const groups = []
  for (const item of appRoutes) {
    if (item.meta.hq && !auth.isHq) continue
    let group = groups.find((entry) => entry.title === item.meta.group)
    if (!group) groups.push((group = { title: item.meta.group, items: [] }))
    group.items.push({ path: `/${item.path}`, title: item.meta.title, icon: item.meta.icon })
  }
  return groups
})

// ---- 门店切换器（仅总管理员）----
const ALL_STORES = 0
const scopeValue = computed({
  get: () => scope.storeId ?? ALL_STORES,
  set: (value) => scope.setStore(value === ALL_STORES ? null : value),
})

onMounted(() => {
  scope.loadStores().catch(() => {})
})

// ---- 用户菜单 ----
const passwordVisible = ref(false)
const passwordSaving = ref(false)
const passwordFormRef = ref()
const passwordForm = reactive({ old_password: '', new_password: '', confirm: '' })
const passwordRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度为 6-64 位', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) =>
        value === passwordForm.new_password ? callback() : callback(new Error('两次输入的新密码不一致')),
      trigger: 'blur',
    },
  ],
}

function openPassword() {
  Object.assign(passwordForm, { old_password: '', new_password: '', confirm: '' })
  passwordVisible.value = true
}

async function submitPassword() {
  try {
    await passwordFormRef.value.validate()
  } catch {
    return
  }
  passwordSaving.value = true
  try {
    await authApi.changePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password,
    })
    ElMessage.success('密码修改成功')
    passwordVisible.value = false
  } catch {
    // 提示已统一弹出
  } finally {
    passwordSaving.value = false
  }
}

async function logout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '退出登录', { type: 'warning', confirmButtonText: '退出' })
  } catch {
    return
  }
  auth.clear()
  scope.reset()
  router.replace('/login')
}

function onCommand(command) {
  if (command === 'password') openPassword()
  else if (command === 'logout') logout()
}
</script>

<template>
  <div class="app-shell">
    <!-- 宽屏：固定侧栏 -->
    <aside v-if="!isMobile" class="app-aside" :class="{ collapsed }">
      <SideMenu :groups="menuGroups" :collapsed="collapsed" />
    </aside>

    <!-- 窄屏：抽屉菜单 -->
    <el-drawer
      v-else
      v-model="drawerVisible"
      direction="ltr"
      size="240px"
      :with-header="false"
      class="menu-drawer"
    >
      <SideMenu :groups="menuGroups" :collapsed="false" />
    </el-drawer>

    <div class="app-body">
      <header class="app-header">
        <div class="header-left">
          <el-button text class="icon-btn" :aria-label="collapsed ? '展开菜单' : '收起菜单'" @click="toggleMenu">
            <el-icon :size="20"><component :is="collapsed || isMobile ? Expand : Fold" /></el-icon>
          </el-button>
          <span v-if="!isMobile" class="header-title">{{ route.meta.title }}</span>
        </div>

        <div class="header-right">
          <!-- 总管理员：门店切换器，决定所有运营数据的范围 -->
          <el-select
            v-if="auth.isHq"
            v-model="scopeValue"
            filterable
            class="scope-select"
            :loading="scope.loading"
            placeholder="选择门店"
          >
            <template #prefix>
              <el-icon><Shop /></el-icon>
            </template>
            <el-option :value="ALL_STORES" label="全部门店" />
            <el-option v-for="store in scope.stores" :key="store.id" :value="store.id" :label="store.name" />
          </el-select>
          <span v-else class="store-badge">
            <el-icon><Shop /></el-icon>
            <span class="store-badge__name">{{ auth.user?.store_name || '本门店' }}</span>
          </span>

          <el-dropdown trigger="click" @command="onCommand">
            <span class="user-entry">
              <span class="user-avatar">{{ (auth.user?.username || '?').slice(0, 1).toUpperCase() }}</span>
              <span v-if="!isMobile" class="user-meta">
                <span class="user-name">{{ auth.user?.username }}</span>
                <span class="user-role">{{ auth.roleText }}</span>
              </span>
              <el-icon class="user-arrow"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="password" :icon="Lock">修改密码</el-dropdown-item>
                <el-dropdown-item command="logout" :icon="SwitchButton" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="app-main">
        <router-view />
      </main>
    </div>

    <el-dialog v-model="passwordVisible" title="修改密码" width="420px" :close-on-click-modal="false">
      <el-form
        ref="passwordFormRef"
        :model="passwordForm"
        :rules="passwordRules"
        label-position="top"
        @submit.prevent
      >
        <el-form-item label="原密码" prop="old_password">
          <el-input v-model="passwordForm.old_password" type="password" show-password autocomplete="current-password" />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input
            v-model="passwordForm.new_password"
            type="password"
            show-password
            autocomplete="new-password"
            placeholder="6-64 位"
          />
        </el-form-item>
        <el-form-item label="确认新密码" prop="confirm">
          <el-input
            v-model="passwordForm.confirm"
            type="password"
            show-password
            autocomplete="new-password"
            @keyup.enter="submitPassword"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordVisible = false">取消</el-button>
        <el-button type="primary" :loading="passwordSaving" @click="submitPassword">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  height: 100%;
}

.app-aside {
  flex: none;
  width: var(--aside-w);
  background: var(--c-card);
  border-right: 1px solid var(--c-border);
  transition: width 0.2s ease;
  overflow: hidden;
}

.app-aside.collapsed {
  width: var(--aside-w-collapsed);
}

.app-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.app-header {
  flex: none;
  height: var(--header-h);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 0 24px 0 12px;
  background: var(--c-card);
  border-bottom: 1px solid var(--c-border);
}

.header-left,
.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.icon-btn {
  width: 36px;
  height: 36px;
  padding: 0;
  color: var(--c-text-2);
}

.header-title {
  font-size: 16px;
  font-weight: 600;
}

.scope-select {
  width: 200px;
}

.store-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 220px;
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--c-primary-soft);
  color: var(--c-primary-dark);
  font-size: 13px;
}

.store-badge__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-entry {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 4px 6px;
  border-radius: var(--radius-ctl);
  cursor: pointer;
  outline: none;
}

.user-entry:hover {
  background: var(--c-bg);
}

.user-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--c-primary);
  color: #fff;
  font-weight: 600;
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.user-name {
  font-weight: 600;
  color: var(--c-text);
}

.user-role {
  font-size: 12px;
  color: var(--c-text-2);
}

.user-arrow {
  color: var(--c-text-2);
}

.app-main {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 24px;
}

@media (max-width: 767px) {
  .app-header {
    padding: 0 12px 0 6px;
  }
  .scope-select {
    width: 150px;
  }
  .store-badge {
    max-width: 150px;
  }
  .app-main {
    padding: 16px;
  }
}
</style>

<style>
/* 菜单抽屉去掉内边距（抽屉挂载在 body 下，不能用 scoped） */
.menu-drawer .el-drawer__body {
  padding: 0;
}
</style>
