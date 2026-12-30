<script setup>
// 登录页：左侧品牌区 + 右侧表单卡片
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { DataLine, Location, Lock, Present, User } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const features = [
  { icon: Location, title: '到店定位签到', desc: '按门店位置与半径校验，签到即得积分' },
  { icon: Present, title: '积分兑换礼品', desc: '礼品上架、库存与核销全流程管理' },
  { icon: DataLine, title: '多门店数据洞察', desc: '签到、积分、兑换趋势一目了然' },
]

async function submit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    await auth.login(form.username.trim(), form.password)
    ElMessage.success('登录成功')
    const redirect = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : '/dashboard'
    router.replace(redirect)
  } catch {
    // 错误提示已统一弹出
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login">
    <section class="login-brand">
      <div class="brand-deco brand-deco--a" />
      <div class="brand-deco brand-deco--b" />
      <div class="brand-inner">
        <div class="brand-head">
          <span class="brand-logo">
            <svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true">
              <path
                d="M16 25s-8-4.9-8-10.9A4.6 4.6 0 0 1 16 11a4.6 4.6 0 0 1 8 3.1C24 20.1 16 25 16 25z"
                fill="none"
                stroke="currentColor"
                stroke-width="2.4"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <span class="brand-name">大健康</span>
        </div>
        <h1 class="brand-title">多门店签到积分<br />兑换管理系统</h1>
        <p class="brand-desc">让每一次到店都有回报，让每一家门店的运营都清晰可见。</p>
        <ul class="feature-list">
          <li v-for="feature in features" :key="feature.title">
            <span class="feature-icon"><el-icon :size="20"><component :is="feature.icon" /></el-icon></span>
            <span>
              <span class="feature-title">{{ feature.title }}</span>
              <span class="feature-desc">{{ feature.desc }}</span>
            </span>
          </li>
        </ul>
      </div>
    </section>

    <section class="login-panel">
      <div class="login-card">
        <h2 class="login-title">欢迎登录</h2>
        <p class="login-sub">门店管理员与总部管理员使用同一入口</p>
        <el-form ref="formRef" :model="form" :rules="rules" size="large" label-position="top" @submit.prevent="submit">
          <el-form-item label="账号" prop="username">
            <el-input v-model="form.username" :prefix-icon="User" placeholder="请输入账号" autocomplete="username" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              :prefix-icon="Lock"
              type="password"
              show-password
              placeholder="请输入密码"
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-button type="primary" size="large" class="login-btn" :loading="loading" @click="submit">登 录</el-button>
        </el-form>
        <p class="login-foot">忘记密码请联系总部管理员重置</p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.login {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  min-height: 100%;
  background: var(--c-card);
}

.login-brand {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  padding: 64px;
  color: #fff;
  background: linear-gradient(145deg, var(--c-primary) 0%, var(--c-primary-dark) 100%);
}

.brand-deco {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
}

.brand-deco--a {
  width: 520px;
  height: 520px;
  top: -180px;
  right: -160px;
}

.brand-deco--b {
  width: 360px;
  height: 360px;
  bottom: -140px;
  left: -100px;
}

.brand-inner {
  position: relative;
  max-width: 480px;
  margin: 0 auto;
}

.brand-head {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-logo {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 46px;
  border-radius: 14px;
  background: #fff;
  color: var(--c-primary);
}

.brand-name {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 2px;
}

.brand-title {
  margin: 48px 0 16px;
  font-size: 40px;
  line-height: 1.3;
  font-weight: 700;
}

.brand-desc {
  margin: 0;
  font-size: 16px;
  line-height: 1.7;
  opacity: 0.88;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin: 48px 0 0;
  padding: 0;
  list-style: none;
}

.feature-list li {
  display: flex;
  align-items: center;
  gap: 14px;
}

.feature-icon {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.16);
}

.feature-title {
  display: block;
  font-size: 15px;
  font-weight: 600;
}

.feature-desc {
  display: block;
  margin-top: 2px;
  font-size: 13px;
  opacity: 0.82;
}

.login-panel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
  background: var(--c-bg);
}

.login-card {
  width: 100%;
  max-width: 420px;
  padding: 44px 40px 36px;
  background: var(--c-card);
  border: 1px solid var(--c-border);
  border-radius: 16px;
  box-shadow: var(--shadow-card);
}

.login-title {
  margin: 0;
  font-size: 26px;
  font-weight: 700;
}

.login-sub {
  margin: 8px 0 32px;
  color: var(--c-text-2);
}

.login-btn {
  width: 100%;
  margin-top: 8px;
  font-size: 16px;
}

.login-foot {
  margin: 24px 0 0;
  text-align: center;
  font-size: 12px;
  color: var(--c-text-2);
}

@media (max-width: 900px) {
  .login {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto 1fr;
  }
  .login-brand {
    padding: 32px 24px;
  }
  .brand-title {
    margin: 20px 0 8px;
    font-size: 26px;
  }
  .brand-title br,
  .feature-list,
  .brand-desc {
    display: none;
  }
  .login-panel {
    align-items: flex-start;
    padding: 24px 16px;
  }
  .login-card {
    padding: 32px 24px 28px;
  }
}
</style>
