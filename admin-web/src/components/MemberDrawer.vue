<script setup>
// 会员档案抽屉：账户概况 + 签到记录 / 积分变动 / 兑换历史（各取最近 100 条）
import { computed, ref, watch } from 'vue'
import { memberApi } from '@/api'
import { CHECKIN_STATUS, LEDGER_TYPE, ORDER_STATUS, deltaText, distanceText, formatNumber, orDash } from '@/utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  memberId: { type: Number, default: null },
})
const emit = defineEmits(['update:modelValue'])

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})

const loading = ref(false)
const detail = ref(null)
const activeTab = ref('checkins')

watch(
  () => [props.modelValue, props.memberId],
  async ([open, memberId]) => {
    if (!open || !memberId) return
    detail.value = null
    activeTab.value = 'checkins'
    loading.value = true
    try {
      const result = await memberApi.detail(memberId)
      if (props.memberId === memberId) detail.value = result
    } catch {
      visible.value = false
    } finally {
      loading.value = false
    }
  },
)

// 多门店账户汇总（门店管理员只有一条）
const totals = computed(() => {
  const accounts = detail.value?.accounts || []
  return {
    points: accounts.reduce((sum, account) => sum + account.points, 0),
    checkins: accounts.reduce((sum, account) => sum + account.checkin_count, 0),
  }
})
</script>

<template>
  <el-drawer v-model="visible" title="会员档案" size="760px">
    <div v-loading="loading" class="member-drawer">
      <template v-if="detail">
        <div class="profile">
          <el-avatar :size="60" :src="detail.member.avatar_url || undefined">
            {{ (detail.member.nickname || '会').slice(0, 1) }}
          </el-avatar>
          <div class="profile-main">
            <p class="profile-name">{{ detail.member.nickname || '未设置昵称' }}</p>
            <p class="profile-meta">
              会员 ID {{ detail.member.id }} · 手机号 {{ orDash(detail.member.phone) }} · 注册于 {{ detail.member.created_at }}
            </p>
          </div>
        </div>

        <div class="stat-row">
          <div class="stat">
            <p class="stat-label">剩余积分</p>
            <p class="stat-value num">{{ formatNumber(totals.points) }}</p>
          </div>
          <div class="stat">
            <p class="stat-label">累计签到</p>
            <p class="stat-value num">{{ formatNumber(totals.checkins) }} <small>次</small></p>
          </div>
          <div class="stat">
            <p class="stat-label">兑换订单</p>
            <p class="stat-value num">{{ detail.orders.length }}<small v-if="detail.orders.length >= 100">+</small> <small>笔</small></p>
          </div>
        </div>

        <h3 class="block-title">门店账户</h3>
        <el-table :data="detail.accounts" size="small" border>
          <el-table-column prop="store_name" label="门店" min-width="140" show-overflow-tooltip />
          <el-table-column label="剩余积分" width="100" align="right">
            <template #default="{ row }"><span class="num">{{ formatNumber(row.points) }}</span></template>
          </el-table-column>
          <el-table-column prop="checkin_count" label="签到次数" width="90" align="right" />
          <el-table-column label="首次签到" width="160">
            <template #default="{ row }">{{ orDash(row.first_checkin_at) }}</template>
          </el-table-column>
          <el-table-column label="最近签到" width="160">
            <template #default="{ row }">{{ orDash(row.last_checkin_at) }}</template>
          </el-table-column>
        </el-table>

        <el-tabs v-model="activeTab" class="tabs">
          <el-tab-pane :label="`签到记录（${detail.checkins.length}）`" name="checkins">
            <el-table :data="detail.checkins" size="small" max-height="420">
              <el-table-column prop="created_at" label="时间" width="160" />
              <el-table-column prop="store_name" label="门店" min-width="120" show-overflow-tooltip />
              <el-table-column label="距门店" width="90" align="right">
                <template #default="{ row }">{{ distanceText(row.distance_m) }}</template>
              </el-table-column>
              <el-table-column label="积分" width="70" align="right">
                <template #default="{ row }">{{ row.points ? `+${row.points}` : '-' }}</template>
              </el-table-column>
              <el-table-column label="状态" width="80">
                <template #default="{ row }">
                  <el-tag :type="CHECKIN_STATUS[row.status]?.type" size="small">
                    {{ CHECKIN_STATUS[row.status]?.text || row.status }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="fail_reason" label="失败原因" min-width="140" show-overflow-tooltip />
              <template #empty><el-empty description="暂无签到记录" :image-size="60" /></template>
            </el-table>
          </el-tab-pane>

          <el-tab-pane :label="`积分变动（${detail.ledger.length}）`" name="ledger">
            <el-table :data="detail.ledger" size="small" max-height="420">
              <el-table-column prop="created_at" label="时间" width="160" />
              <el-table-column prop="store_name" label="门店" min-width="120" show-overflow-tooltip />
              <el-table-column label="类型" width="100">
                <template #default="{ row }">
                  <el-tag :type="LEDGER_TYPE[row.type]?.type" size="small">{{ LEDGER_TYPE[row.type]?.text || row.type }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="变动" width="90" align="right">
                <template #default="{ row }">
                  <span class="num" :class="row.delta > 0 ? 'text-success' : 'text-danger'">{{ deltaText(row.delta) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="余额" width="90" align="right">
                <template #default="{ row }"><span class="num">{{ formatNumber(row.balance_after) }}</span></template>
              </el-table-column>
              <el-table-column prop="remark" label="备注" min-width="140" show-overflow-tooltip />
              <template #empty><el-empty description="暂无积分变动" :image-size="60" /></template>
            </el-table>
          </el-tab-pane>

          <el-tab-pane :label="`兑换历史（${detail.orders.length}）`" name="orders">
            <el-table :data="detail.orders" size="small" max-height="420">
              <el-table-column prop="created_at" label="兑换时间" width="160" />
              <el-table-column prop="gift_name" label="礼品" min-width="140" show-overflow-tooltip />
              <el-table-column prop="store_name" label="门店" min-width="120" show-overflow-tooltip />
              <el-table-column label="消耗积分" width="90" align="right">
                <template #default="{ row }"><span class="num">{{ formatNumber(row.points_cost) }}</span></template>
              </el-table-column>
              <el-table-column label="状态" width="90">
                <template #default="{ row }">
                  <el-tag :type="ORDER_STATUS[row.status]?.type" size="small">{{ ORDER_STATUS[row.status]?.text || row.status }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="verify_code" label="核销码" width="100" />
              <template #empty><el-empty description="暂无兑换记录" :image-size="60" /></template>
            </el-table>
          </el-tab-pane>
        </el-tabs>
        <p class="footnote">各标签页最多展示最近 100 条记录，完整数据请到对应页面按会员昵称或手机号查询。</p>
      </template>
    </div>
  </el-drawer>
</template>

<style scoped>
.member-drawer {
  min-height: 240px;
}

.profile {
  display: flex;
  align-items: center;
  gap: 16px;
}

.profile :deep(.el-avatar) {
  flex: none;
  background: var(--c-primary);
  font-size: 22px;
}

.profile-name {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.profile-meta {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--c-text-2);
}

.stat-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin: 20px 0 8px;
}

.stat {
  padding: 14px 16px;
  border-radius: var(--radius-card);
  background: var(--c-primary-soft);
}

.stat-label {
  margin: 0;
  font-size: 12px;
  color: var(--c-text-2);
}

.stat-value {
  margin: 4px 0 0;
  font-size: 22px;
  font-weight: 700;
  color: var(--c-primary-dark);
}

.stat-value small {
  font-size: 12px;
  font-weight: 400;
}

.block-title {
  margin: 20px 0 10px;
  font-size: 14px;
  font-weight: 600;
}

.tabs {
  margin-top: 20px;
}

.footnote {
  margin: 12px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}
</style>
