<script setup>
// 总部 - 全局规则
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { hqApi } from '@/api'

const DATETIME_FORMAT = 'YYYY-MM-DD HH:mm:ss'

const loading = ref(false)
const saving = ref(false)
const loaded = ref(false)
const formRef = ref()
const form = reactive({
  rule_mode: 'store',
  radius_m: 100,
  points_per_checkin: 10,
  daily_limit: 1,
  weekly_limit: 0,
  member_daily_total_limit: 0,
  max_accuracy_m: 500,
  phone_auth_enabled: false,
  points_expire_enabled: false,
  points_expire_days: 365,
  activity_start: null,
  activity_end: null,
})

const numberRule = (message) => [{ required: true, type: 'number', message, trigger: 'change' }]
const rules = {
  radius_m: numberRule('请输入签到半径'),
  points_per_checkin: numberRule('请输入单次签到积分'),
  daily_limit: numberRule('请输入每日上限'),
  weekly_limit: numberRule('请输入每周上限'),
  member_daily_total_limit: numberRule('请输入跨门店每日总上限'),
  max_accuracy_m: numberRule('请输入最大定位误差'),
  points_expire_days: numberRule('请输入有效期天数'),
  activity_end: [
    {
      validator: (_rule, value, callback) =>
        value && form.activity_start && value <= form.activity_start
          ? callback(new Error('活动结束时间必须晚于开始时间'))
          : callback(),
      trigger: 'change',
    },
  ],
}

function fill(data) {
  for (const key of Object.keys(form)) form[key] = data[key] ?? null
}

async function load() {
  loading.value = true
  try {
    fill(await hqApi.getConfig())
    loaded.value = true
  } catch {
    // 提示已统一弹出
  } finally {
    loading.value = false
  }
}

onMounted(load)

/** 后端按 ISO 格式解析时间，把空格换成 T；未设置传 null。 */
function toIso(value) {
  return value ? value.replace(' ', 'T') : null
}

async function save() {
  try {
    await formRef.value.validate()
  } catch {
    ElMessage.warning('请先修正表单中标红的项')
    return
  }
  saving.value = true
  try {
    const result = await hqApi.updateConfig({
      ...form,
      activity_start: toIso(form.activity_start),
      activity_end: toIso(form.activity_end),
    })
    fill(result)
    ElMessage.success('全局规则已保存')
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
        <h1 class="page-title">全局规则</h1>
        <p class="page-desc">对全部门店生效的签到、积分与活动规则</p>
      </div>
    </div>

    <div v-loading="loading" class="config-wrap">
      <el-form v-if="loaded" ref="formRef" :model="form" :rules="rules" label-position="top" class="config-form">
        <el-card shadow="never">
          <h2 class="card-title">规则模式</h2>
          <p class="card-sub">决定签到半径、单次积分、每日/每周上限以谁的设置为准</p>
          <el-radio-group v-model="form.rule_mode" class="mode-group">
            <el-radio value="global" border class="mode-option">
              <span class="mode-title">全局统一</span>
              <span class="mode-desc">所有门店都使用下方「全局签到规则」，门店自己填写的规则值会保留但不生效。适合全品牌统一活动。</span>
            </el-radio>
            <el-radio value="store" border class="mode-option">
              <span class="mode-title">各门店自定义</span>
              <span class="mode-desc">每家门店使用自己在「门店设置」里填写的规则，下方全局签到规则仅作为备用配置保存。适合门店情况差异较大时使用。</span>
            </el-radio>
          </el-radio-group>
        </el-card>

        <el-card shadow="never">
          <h2 class="card-title">全局签到规则</h2>
          <p class="card-sub">
            {{ form.rule_mode === 'global' ? '当前为全局统一模式，以下规则对全部门店生效' : '当前为各门店自定义模式，以下规则暂不生效' }}
          </p>
          <div class="field-grid">
            <el-form-item label="签到半径（米）" prop="radius_m">
              <el-input-number v-model="form.radius_m" :min="10" :max="5000" :precision="0" />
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
        </el-card>

        <el-card shadow="never">
          <h2 class="card-title">通用限制</h2>
          <p class="card-sub">无论哪种规则模式都生效</p>
          <div class="field-grid">
            <el-form-item label="单用户每日跨门店总上限（次）" prop="member_daily_total_limit">
              <el-input-number v-model="form.member_daily_total_limit" :min="0" :max="1000" :precision="0" />
              <span class="field-tip">同一会员一天内在所有门店的签到总次数，0 表示不限</span>
            </el-form-item>
            <el-form-item label="最大定位误差（米）" prop="max_accuracy_m">
              <el-input-number v-model="form.max_accuracy_m" :min="0" :max="10000" :precision="0" />
              <span class="field-tip">定位精度差于该值时拒绝签到，0 表示不校验</span>
            </el-form-item>
          </div>
          <el-form-item label="手机号授权">
            <el-switch v-model="form.phone_auth_enabled" active-text="开启" inactive-text="关闭" inline-prompt />
            <span class="field-tip">开启后会员需在小程序授权手机号</span>
          </el-form-item>
        </el-card>

        <el-card shadow="never">
          <h2 class="card-title">积分有效期</h2>
          <el-alert
            type="warning"
            :closable="false"
            show-icon
            title="积分过期的自动清理将在二期上线，当前仅保存配置"
            class="expire-alert"
          />
          <div class="field-grid">
            <el-form-item label="积分有效期">
              <el-switch v-model="form.points_expire_enabled" active-text="开启" inactive-text="关闭" inline-prompt />
              <span class="field-tip">当前仅保存配置，不会实际清理积分</span>
            </el-form-item>
            <el-form-item label="有效期天数" prop="points_expire_days">
              <el-input-number v-model="form.points_expire_days" :min="1" :max="3650" :precision="0" />
              <span class="field-tip">自动清理二期上线后生效</span>
            </el-form-item>
          </div>
        </el-card>

        <el-card shadow="never">
          <h2 class="card-title">活动时间</h2>
          <p class="card-sub">留空表示不限制；设置后仅在活动时间内可以签到</p>
          <div class="field-grid">
            <el-form-item label="活动开始时间" prop="activity_start">
              <el-date-picker
                v-model="form.activity_start"
                type="datetime"
                :value-format="DATETIME_FORMAT"
                placeholder="不限制"
                @change="formRef.validateField('activity_end').catch(() => {})"
              />
            </el-form-item>
            <el-form-item label="活动结束时间" prop="activity_end">
              <el-date-picker v-model="form.activity_end" type="datetime" :value-format="DATETIME_FORMAT" placeholder="不限制" />
            </el-form-item>
          </div>
        </el-card>

        <div class="save-bar">
          <el-button type="primary" size="large" :loading="saving" @click="save">保存全局规则</el-button>
          <el-button size="large" :disabled="saving" @click="load">放弃修改</el-button>
        </div>
      </el-form>

      <el-card v-else-if="!loading" shadow="never">
        <el-empty description="全局规则加载失败">
          <el-button type="primary" @click="load">重新加载</el-button>
        </el-empty>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.config-wrap {
  min-height: 240px;
  max-width: 960px;
}

.config-form {
  display: flex;
  flex-direction: column;
  gap: var(--gap);
}

.config-form .card-title + .field-grid,
.config-form .card-sub + .field-grid {
  margin-top: 20px;
}

.mode-group {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 20px;
  width: 100%;
}

.mode-group .mode-option {
  height: auto;
  margin: 0 !important;
  padding: 16px;
  align-items: flex-start;
  white-space: normal;
  border-radius: var(--radius-card);
}

.mode-group .mode-option.is-checked {
  background: var(--c-primary-soft);
}

.mode-option :deep(.el-radio__input) {
  margin-top: 3px;
}

.mode-option :deep(.el-radio__label) {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.mode-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--c-text);
}

.mode-desc {
  font-size: 13px;
  font-weight: 400;
  line-height: 1.6;
  color: var(--c-text-2);
}

.field-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 32px;
}

.field-grid :deep(.el-input-number) {
  flex: none;
  width: 160px;
}

.expire-alert {
  margin: 16px 0 20px;
}

.save-bar {
  position: sticky;
  bottom: 0;
  display: flex;
  gap: 12px;
  padding: 16px 0 4px;
  background: linear-gradient(to top, var(--c-bg) 70%, transparent);
}

.save-bar .el-button--primary {
  min-width: 160px;
}

@media (max-width: 767px) {
  .mode-group,
  .field-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
