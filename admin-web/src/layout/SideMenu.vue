<script setup>
// 侧边菜单内容：品牌区 + 分组菜单。宽屏侧栏与窄屏抽屉共用。
import { useRoute } from 'vue-router'

defineProps({
  groups: { type: Array, required: true },
  collapsed: { type: Boolean, default: false },
})

const route = useRoute()
</script>

<template>
  <div class="side-menu" :class="{ collapsed }">
    <div class="brand">
      <span class="brand-logo">
        <svg viewBox="0 0 32 32" width="20" height="20" aria-hidden="true">
          <path
            d="M16 25s-8-4.9-8-10.9A4.6 4.6 0 0 1 16 11a4.6 4.6 0 0 1 8 3.1C24 20.1 16 25 16 25z"
            fill="none"
            stroke="#fff"
            stroke-width="2.4"
            stroke-linejoin="round"
          />
        </svg>
      </span>
      <span v-if="!collapsed" class="brand-text">
        <span class="brand-name">大健康</span>
        <span class="brand-sub">签到积分管理后台</span>
      </span>
    </div>

    <el-scrollbar class="menu-scroll">
      <el-menu :default-active="route.path" :collapse="collapsed" :collapse-transition="false" router>
        <template v-for="group in groups" :key="group.title">
          <li v-if="!collapsed" class="menu-group" role="presentation">{{ group.title }}</li>
          <li v-else class="menu-divider" role="presentation" />
          <el-menu-item v-for="item in group.items" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.title }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-scrollbar>
  </div>
</template>

<style scoped>
.side-menu {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--c-card);
}

.brand {
  flex: none;
  display: flex;
  align-items: center;
  gap: 10px;
  height: var(--header-h);
  padding: 0 16px;
  border-bottom: 1px solid var(--c-border);
  white-space: nowrap;
}

.side-menu.collapsed .brand {
  justify-content: center;
  padding: 0;
}

.brand-logo {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--c-primary), var(--c-primary-dark));
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.brand-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--c-text);
}

.brand-sub {
  font-size: 12px;
  color: var(--c-text-2);
}

.menu-scroll {
  flex: 1;
  min-height: 0;
}

.el-menu {
  border-right: none;
  padding: 8px 10px 16px;
  --el-menu-item-height: 44px;
  --el-menu-text-color: #3b4654;
  --el-menu-hover-bg-color: var(--c-bg);
  --el-menu-base-level-padding: 14px;
}

.el-menu--collapse {
  width: auto;
  padding: 8px 10px;
}

.menu-group {
  padding: 16px 14px 6px;
  font-size: 12px;
  color: var(--c-text-2);
  letter-spacing: 1px;
  list-style: none;
}

.menu-divider {
  height: 1px;
  margin: 10px 6px;
  background: var(--c-border);
  list-style: none;
}

.menu-divider:first-child {
  display: none;
}

.el-menu-item {
  margin: 2px 0;
  border-radius: var(--radius-ctl);
}

.el-menu-item.is-active {
  background: var(--c-primary-soft);
  color: var(--c-primary-dark);
  font-weight: 600;
}

.el-menu--collapse .el-menu-item {
  justify-content: center;
  padding: 0;
}

.el-menu--collapse .el-menu-item :deep(.el-menu-tooltip__trigger) {
  justify-content: center;
  padding: 0;
}
</style>
