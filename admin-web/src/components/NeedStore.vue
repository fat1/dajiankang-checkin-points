<script setup>
// 总管理员未选择具体门店时的引导（代替报错）
import { Shop } from '@element-plus/icons-vue'

defineProps({
  description: { type: String, default: '该功能需要落在具体门店上，请先在顶部选择门店' },
})
</script>

<template>
  <el-card shadow="never">
    <el-empty :image-size="0" class="need-store">
      <template #image>
        <span class="need-store__icon"><el-icon :size="34"><Shop /></el-icon></span>
      </template>
      <template #description>
        <p class="need-store__title">请先在顶部选择门店</p>
        <p class="need-store__desc">{{ description }}</p>
      </template>
    </el-empty>
  </el-card>
</template>

<style scoped>
.need-store {
  padding: 56px 0;
}

.need-store :deep(.el-empty__image) {
  width: auto;
  height: auto;
}

.need-store__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: var(--c-primary-soft);
  color: var(--c-primary);
}

.need-store__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--c-text);
}

.need-store__desc {
  margin: 8px 0 0;
  color: var(--c-text-2);
}
</style>
