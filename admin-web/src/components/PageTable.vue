<script setup>
// 表格页统一结构：筛选区 + 工具栏（导出/打印）+ 表格 + 分页。配合 useTablePage 使用。
import { Download, Printer, RefreshLeft, Refresh, Search } from '@element-plus/icons-vue'

defineProps({
  // useTablePage 返回的状态对象
  state: { type: Object, required: true },
  printable: { type: Boolean, default: false },
})

function print() {
  window.print()
}
</script>

<template>
  <div class="page-table">
    <el-card v-if="$slots.filters" shadow="never" class="filter-card no-print">
      <el-form inline class="filter-form" @submit.prevent @keyup.enter="state.search()">
        <slot name="filters" />
        <el-form-item class="filter-actions">
          <el-button type="primary" :icon="Search" @click="state.search()">查询</el-button>
          <el-button :icon="RefreshLeft" @click="state.reset()">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="table-card">
      <div class="table-toolbar no-print">
        <div class="toolbar-left">
          <slot name="toolbar-left">
            <span class="text-2">共 {{ state.total }} 条</span>
          </slot>
        </div>
        <div class="toolbar-right">
          <slot name="toolbar" />
          <el-button v-if="state.canExport" :icon="Download" :loading="state.exporting" @click="state.exportFile()">
            导出
          </el-button>
          <el-button v-if="printable" :icon="Printer" @click="print">打印</el-button>
          <el-tooltip content="刷新" placement="top">
            <el-button :icon="Refresh" circle @click="state.reload()" />
          </el-tooltip>
        </div>
      </div>

      <div v-loading="state.loading" class="print-area">
        <slot />
      </div>

      <div v-if="state.paginated && state.total > 0" class="table-pagination no-print">
        <el-pagination
          background
          :current-page="state.page"
          :page-size="state.pageSize"
          :page-sizes="state.pageSizes"
          :total="state.total"
          :pager-count="5"
          layout="total, sizes, prev, pager, next"
          @current-change="state.changePage"
          @size-change="state.changePageSize"
        />
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.page-table {
  display: flex;
  flex-direction: column;
  gap: var(--gap);
}

.filter-card :deep(.el-card__body) {
  padding-bottom: 2px;
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  gap: 0 4px;
}

.filter-form :deep(.el-form-item) {
  margin-right: 16px;
}

.filter-form :deep(.el-input),
.filter-form :deep(.el-select) {
  width: 200px;
}

.filter-form :deep(.el-date-editor--daterange) {
  width: 260px;
}

.table-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.toolbar-right {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.toolbar-right :deep(.el-button + .el-button) {
  margin-left: 0;
}

.table-pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
  overflow-x: auto;
}

@media (max-width: 767px) {
  .filter-form :deep(.el-form-item) {
    width: 100%;
    margin-right: 0;
  }
  .filter-form :deep(.el-input),
  .filter-form :deep(.el-select),
  .filter-form :deep(.el-date-editor--daterange) {
    width: 100%;
  }
  .table-pagination {
    justify-content: flex-start;
  }
  .table-pagination :deep(.el-pagination__sizes),
  .table-pagination :deep(.el-pagination__total) {
    display: none;
  }
}
</style>
