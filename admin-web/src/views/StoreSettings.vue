<script setup>
// 门店设置：编辑当前门店的信息、位置与签到规则
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import NeedStore from '@/components/NeedStore.vue'
import StoreForm from '@/components/StoreForm.vue'
import { storeApi } from '@/api'
import { useScopeStore } from '@/stores/scope'

const scope = useScopeStore()

const loading = ref(false)
const saving = ref(false)
const store = ref(null)

async function load() {
  store.value = null
  // 总管理员未选门店时不请求接口，直接展示引导
  if (scope.needStore) return
  loading.value = true
  try {
    store.value = await storeApi.get()
  } catch {
    // 提示已统一弹出
  } finally {
    loading.value = false
  }
}

watch(() => scope.activeStoreId, load, { immediate: true })

async function save(payload) {
  saving.value = true
  try {
    store.value = await storeApi.update(payload)
    ElMessage.success('门店设置已保存')
    // 门店名称可能变化，刷新顶部切换器
    scope.loadStores().catch(() => {})
  } catch {
    // 提示已统一弹出
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">门店设置</h1>
        <p class="page-desc">门店信息、签到位置与签到规则</p>
      </div>
    </div>

    <NeedStore v-if="scope.needStore" description="门店设置针对单家门店，请先在顶部的门店切换器中选择要设置的门店" />

    <el-card v-else v-loading="loading" shadow="never" class="settings-card">
      <StoreForm v-if="store" :store="store" :saving="saving" submit-text="保存设置" @submit="save" />
      <el-empty v-else-if="!loading" description="门店信息加载失败">
        <el-button type="primary" @click="load">重新加载</el-button>
      </el-empty>
    </el-card>
  </div>
</template>

<style scoped>
.settings-card {
  min-height: 320px;
}

.settings-card :deep(.el-card__body) {
  padding: 28px;
}

@media (max-width: 767px) {
  .settings-card :deep(.el-card__body) {
    padding: 16px;
  }
}
</style>
