<script setup>
// 门店表单（基本信息 + 地图选点 + 签到规则）。门店设置页与总部门店管理的新增/编辑共用。
import { computed, reactive, ref, watch } from 'vue'
import MapPicker from './MapPicker.vue'
import { ruleSummary } from '@/utils/format'

const props = defineProps({
  // 门店数据（接口返回的结构）；为 null 表示新增
  store: { type: Object, default: null },
  saving: { type: Boolean, default: false },
  submitText: { type: String, default: '保存' },
  // 抽屉内使用时改为上下排列
  stacked: { type: Boolean, default: false },
})
const emit = defineEmits(['submit'])

const EMPTY = {
  name: '',
  address: '',
  phone: '',
  latitude: null,
  longitude: null,
  radius_m: 100,
  points_per_checkin: 10,
  daily_limit: 1,
  weekly_limit: 0,
  checkin_enabled: true,
}

const formRef = ref()
const form = reactive({ ...EMPTY })

watch(
  () => props.store,
  (store) => {
    for (const key of Object.keys(EMPTY)) form[key] = store ? store[key] : EMPTY[key]
    formRef.value?.clearValidate()
  },
  { immediate: true },
)

const isGlobalMode = computed(() => props.store?.rule_mode === 'global')

const rules = {
  name: [{ required: true, message: '请输入门店名称', trigger: 'blur' }],
  latitude: [{ required: true, type: 'number', message: '请在地图上选点或输入纬度', trigger: 'change' }],
  longitude: [{ required: true, type: 'number', message: '请在地图上选点或输入经度', trigger: 'change' }],
  radius_m: [{ required: true, type: 'number', message: '请输入签到半径', trigger: 'change' }],
  points_per_checkin: [{ required: true, type: 'number', message: '请输入单次签到积分', trigger: 'change' }],
  daily_limit: [{ required: true, type: 'number', message: '请输入每日上限', trigger: 'change' }],
  weekly_limit: [{ required: true, type: 'number', message: '请输入每周上限', trigger: 'change' }],
}

async function submit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  emit('submit', { ...form })
}

defineExpose({ submit })
</script>

<template>
  <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="store-form" :class="{ stacked }">
    <div class="store-form__fields">
      <h3 class="section-title">基本信息</h3>
      <el-form-item label="门店名称" prop="name">
        <el-input v-model="form.name" maxlength="100" placeholder="如：大健康 · 人民路店" />
      </el-form-item>
      <el-form-item label="门店地址" prop="address">
        <el-input v-model="form.address" maxlength="255" placeholder="详细地址" />
      </el-form-item>
      <el-form-item label="联系电话" prop="phone">
        <el-input v-model="form.phone" maxlength="30" placeholder="门店电话" />
      </el-form-item>
      <div class="grid-2">
        <el-form-item label="经度" prop="longitude">
          <el-input-number
            v-model="form.longitude"
            :min="-180"
            :max="180"
            :precision="6"
            :controls="false"
            :value-on-clear="null"
            placeholder="如 116.397428"
          />
        </el-form-item>
        <el-form-item label="纬度" prop="latitude">
          <el-input-number
            v-model="form.latitude"
            :min="-90"
            :max="90"
            :precision="6"
            :controls="false"
            :value-on-clear="null"
            placeholder="如 39.909230"
          />
        </el-form-item>
      </div>

      <h3 class="section-title">签到规则</h3>
      <el-alert v-if="isGlobalMode" type="warning" :closable="false" show-icon class="rule-alert">
        <template #title>
          当前为全局统一规则，实际生效值为：{{ ruleSummary(store.effective_rule) }}。下方门店自定义值会保存，但需总部切换为「各门店自定义」后才生效。
        </template>
      </el-alert>
      <div class="grid-2">
        <el-form-item label="签到半径（米）" prop="radius_m">
          <el-input-number v-model="form.radius_m" :min="10" :max="5000" :step="10" :precision="0" />
        </el-form-item>
        <el-form-item label="单次签到积分" prop="points_per_checkin">
          <el-input-number v-model="form.points_per_checkin" :min="0" :max="100000" :precision="0" />
        </el-form-item>
        <el-form-item label="每日签到上限（次）" prop="daily_limit">
          <el-input-number v-model="form.daily_limit" :min="0" :max="100" :precision="0" />
          <span class="field-tip">0 表示不限</span>
        </el-form-item>
        <el-form-item label="每周签到上限（次）" prop="weekly_limit">
          <el-input-number v-model="form.weekly_limit" :min="0" :max="700" :precision="0" />
          <span class="field-tip">0 表示不限</span>
        </el-form-item>
      </div>
      <el-form-item label="签到活动">
        <el-switch v-model="form.checkin_enabled" active-text="开启" inactive-text="关闭" inline-prompt />
        <span class="field-tip">关闭后会员无法在本店签到</span>
      </el-form-item>

      <div v-if="!stacked" class="store-form__actions">
        <el-button type="primary" size="large" :loading="saving" @click="submit">{{ submitText }}</el-button>
      </div>
    </div>

    <div class="store-form__map">
      <h3 class="section-title">地图选点</h3>
      <MapPicker
        v-model:latitude="form.latitude"
        v-model:longitude="form.longitude"
        :radius="form.radius_m || 0"
        :height="stacked ? '320px' : '520px'"
      />
    </div>
  </el-form>
</template>

<style scoped>
.store-form {
  display: grid;
  grid-template-columns: minmax(320px, 460px) minmax(0, 1fr);
  gap: 32px;
  align-items: start;
}

.store-form.stacked {
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
}

.section-title {
  margin: 0 0 16px;
  padding-left: 10px;
  border-left: 3px solid var(--c-primary);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.2;
}

.store-form__fields .section-title:not(:first-child) {
  margin-top: 28px;
}

.grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}

.grid-2 :deep(.el-input-number) {
  width: 150px;
  max-width: 100%;
}

.rule-alert {
  margin-bottom: 16px;
}

.rule-alert :deep(.el-alert__title) {
  line-height: 1.6;
}

.store-form__actions {
  margin-top: 12px;
}

.store-form__actions .el-button {
  min-width: 140px;
}

@media (max-width: 1100px) {
  .store-form {
    grid-template-columns: minmax(0, 1fr);
    gap: 8px;
  }
}

@media (max-width: 480px) {
  .grid-2 {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
