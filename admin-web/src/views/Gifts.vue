<script setup>
// 礼品管理：列表、上下架开关、侧边抽屉新增/编辑（含图片上传）
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Picture, Plus } from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable.vue'
import { giftApi } from '@/api'
import { useTablePage } from '@/composables/useTablePage'
import { useAuthStore } from '@/stores/auth'
import { useScopeStore } from '@/stores/scope'
import { formatNumber } from '@/utils/format'

const auth = useAuthStore()
const scope = useScopeStore()
const table = useTablePage({
  fetcher: giftApi.list,
  defaults: { keyword: '', on_shelf: '' },
})

const EMPTY = { name: '', image_url: '', description: '', points_cost: 100, stock: 0, on_shelf: true }

const drawerVisible = ref(false)
const saving = ref(false)
const uploading = ref(false)
const editingId = ref(null)
const editingStoreName = ref('')
const formRef = ref()
const form = reactive({ ...EMPTY })
const rules = {
  name: [{ required: true, message: '请输入礼品名称', trigger: 'blur' }],
  points_cost: [{ required: true, type: 'number', message: '请输入所需积分', trigger: 'change' }],
  stock: [{ required: true, type: 'number', message: '请输入库存', trigger: 'change' }],
}

function openCreate() {
  editingId.value = null
  editingStoreName.value = scope.currentStore?.name || auth.user?.store_name || ''
  Object.assign(form, EMPTY)
  drawerVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  editingStoreName.value = row.store_name
  for (const key of Object.keys(EMPTY)) form[key] = row[key]
  drawerVisible.value = true
}

function beforeUpload(file) {
  if (!/\.(jpe?g|png|webp|gif)$/i.test(file.name)) {
    ElMessage.error('仅支持 jpg、png、webp、gif 图片')
    return false
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.error('图片不能超过 5MB')
    return false
  }
  return true
}

async function uploadImage({ file }) {
  uploading.value = true
  try {
    const result = await giftApi.upload(file)
    form.image_url = result.url
    ElMessage.success('图片上传成功')
  } catch {
    // 提示已统一弹出
  } finally {
    uploading.value = false
  }
}

async function submit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    if (editingId.value) await giftApi.update(editingId.value, { ...form })
    else await giftApi.create({ ...form })
    ElMessage.success(editingId.value ? '礼品已保存' : '礼品已新增')
    drawerVisible.value = false
    table.reload()
  } catch {
    // 提示已统一弹出
  } finally {
    saving.value = false
  }
}

/** 表格内直接切换上下架（接口需要完整礼品数据）。 */
async function toggleShelf(row, value) {
  row.shelfLoading = true
  try {
    const { name, image_url, description, points_cost, stock } = row
    await giftApi.update(row.id, { name, image_url, description, points_cost, stock, on_shelf: value })
    row.on_shelf = value
    ElMessage.success(value ? '已上架' : '已下架')
  } catch {
    // 提示已统一弹出
  } finally {
    row.shelfLoading = false
  }
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1 class="page-title">礼品管理</h1>
        <p class="page-desc">维护可兑换礼品的积分、库存与上下架状态</p>
      </div>
    </div>

    <el-alert
      v-if="scope.needStore"
      type="info"
      show-icon
      :closable="false"
      title="当前查看的是全部门店的礼品。新增礼品需要落在具体门店上，请先在顶部选择门店。"
    />

    <PageTable :state="table">
      <template #filters>
        <el-form-item label="礼品名称">
          <el-input v-model="table.filters.keyword" placeholder="输入名称搜索" clearable @clear="table.search()" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="table.filters.on_shelf" placeholder="全部" clearable @change="table.search()">
            <el-option value="true" label="已上架" />
            <el-option value="false" label="已下架" />
          </el-select>
        </el-form-item>
      </template>

      <template #toolbar>
        <el-tooltip :disabled="!scope.needStore" content="请先在顶部选择门店" placement="top">
          <span>
            <el-button type="primary" :icon="Plus" :disabled="scope.needStore" @click="openCreate">新增礼品</el-button>
          </span>
        </el-tooltip>
      </template>

      <el-table :data="table.items">
        <el-table-column label="图片" width="90">
          <template #default="{ row }">
            <el-image
              v-if="row.image_url"
              :src="row.image_url"
              :preview-src-list="[row.image_url]"
              preview-teleported
              fit="cover"
              class="thumb"
            >
              <template #error>
                <span class="thumb thumb--empty"><el-icon><Picture /></el-icon></span>
              </template>
            </el-image>
            <span v-else class="thumb thumb--empty"><el-icon><Picture /></el-icon></span>
          </template>
        </el-table-column>
        <el-table-column label="名称" min-width="200">
          <template #default="{ row }">
            <p class="gift-name">{{ row.name }}</p>
            <p v-if="row.description" class="gift-desc">{{ row.description }}</p>
          </template>
        </el-table-column>
        <el-table-column v-if="auth.isHq" prop="store_name" label="门店" min-width="140" show-overflow-tooltip />
        <el-table-column label="所需积分" width="120" align="right">
          <template #default="{ row }"><span class="num cost">{{ formatNumber(row.points_cost) }}</span></template>
        </el-table-column>
        <el-table-column label="库存" width="110" align="right">
          <template #default="{ row }">
            <el-tag v-if="row.stock === 0" type="danger" size="small">已兑完</el-tag>
            <span v-else class="num">{{ formatNumber(row.stock) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="上架" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              :model-value="row.on_shelf"
              :loading="row.shelfLoading"
              @change="(value) => toggleShelf(row, value)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="openEdit(row)">编辑</el-button>
          </template>
        </el-table-column>
        <template #empty><el-empty description="暂无礼品" :image-size="80" /></template>
      </el-table>
    </PageTable>

    <el-drawer v-model="drawerVisible" :title="editingId ? '编辑礼品' : '新增礼品'" size="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item v-if="editingStoreName" label="所属门店">
          <el-tag type="info">{{ editingStoreName }}</el-tag>
        </el-form-item>
        <el-form-item label="礼品图片">
          <el-upload
            class="uploader"
            accept=".jpg,.jpeg,.png,.webp,.gif"
            :show-file-list="false"
            :before-upload="beforeUpload"
            :http-request="uploadImage"
          >
            <div v-loading="uploading" class="uploader-box">
              <img v-if="form.image_url" :src="form.image_url" alt="礼品图片" />
              <div v-else class="uploader-empty">
                <el-icon :size="24"><Plus /></el-icon>
                <span>点击上传</span>
              </div>
            </div>
          </el-upload>
          <div class="upload-side">
            <p class="field-tip">支持 jpg、png、webp、gif，不超过 5MB，建议正方形。</p>
            <el-button v-if="form.image_url" link type="danger" @click="form.image_url = ''">移除图片</el-button>
          </div>
        </el-form-item>
        <el-form-item label="礼品名称" prop="name">
          <el-input v-model="form.name" maxlength="100" show-word-limit placeholder="如：养生茶礼盒" />
        </el-form-item>
        <div class="grid-2">
          <el-form-item label="所需积分" prop="points_cost">
            <el-input-number v-model="form.points_cost" :min="1" :max="10000000" :precision="0" />
          </el-form-item>
          <el-form-item label="库存" prop="stock">
            <el-input-number v-model="form.stock" :min="0" :max="10000000" :precision="0" />
          </el-form-item>
        </div>
        <el-form-item label="礼品说明">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            maxlength="2000"
            show-word-limit
            placeholder="兑换须知、规格等"
          />
        </el-form-item>
        <el-form-item label="上架状态">
          <el-switch v-model="form.on_shelf" active-text="上架" inactive-text="下架" inline-prompt />
          <span class="field-tip">下架后小程序不再展示</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.thumb {
  display: block;
  width: 56px;
  height: 56px;
  border-radius: var(--radius-ctl);
  overflow: hidden;
}

.thumb--empty {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--c-bg);
  color: #b6bfca;
  font-size: 22px;
}

.gift-name {
  margin: 0;
  font-weight: 500;
}

.gift-desc {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cost {
  font-weight: 600;
  color: var(--c-primary-dark);
}

.uploader {
  flex: none;
}

.uploader-box {
  width: 120px;
  height: 120px;
  border: 1px dashed #cfd6de;
  border-radius: var(--radius-card);
  overflow: hidden;
  transition: border-color 0.15s ease;
}

.uploader-box:hover {
  border-color: var(--c-primary);
}

.uploader-box img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.uploader-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 100%;
  color: var(--c-text-2);
  font-size: 12px;
  line-height: 1;
}

.upload-side {
  flex: 1;
  min-width: 160px;
}

.upload-side .field-tip {
  margin: 0 0 4px 16px;
}

.upload-side .el-button {
  margin-left: 16px;
}

.grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}
</style>
