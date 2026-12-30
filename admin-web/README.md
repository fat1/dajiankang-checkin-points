# 大健康多门店签到积分兑换系统 - 管理后台

门店后台与总部后台合一，按登录账号的角色（门店管理员 / 总管理员）显示菜单。

技术栈：Vue 3 + Vite + Element Plus + Pinia + vue-router + axios + ECharts + Leaflet。

## 启动

需要 Node 20.19+（已在 Node 24 / npm 11 下验证构建）。

```powershell
cd admin-web
npm install
npm run dev      # 开发，默认 http://localhost:5173
npm run build    # 生产构建，产物在 dist/
npm run preview  # 本地预览构建产物（沿用同一套代理配置）
```

开发前请先启动后端（默认 `http://127.0.0.1:8000`）。

> 三个命令都经由 `scripts/vite.mjs` 启动 Vite：它在加载 Vite 前设置 `RAYON_NUM_THREADS=1`。
> 原因是 Vite 8 的打包器（rolldown）默认按 CPU 核数开线程，在系统可用提交内存不足时会报
> `memory allocation of ... bytes failed` 而失败；限制线程后可稳定通过。内存充裕的机器可自行设置
> 该环境变量为更大的值。

## 代理说明

开发服务器在 `vite.config.js` 中配置了代理，前端始终用相对路径请求：

| 路径 | 转发到 | 用途 |
| --- | --- | --- |
| `/api` | `http://127.0.0.1:8000` | 全部接口 |
| `/uploads` | `http://127.0.0.1:8000` | 礼品图片等上传文件 |

后端地址变化时修改 `vite.config.js` 顶部的 `BACKEND` 常量。

生产部署时由 Nginx 等把 `/api`、`/uploads` 反向代理到后端，并把其余路径回退到 `index.html`
（路由使用 history 模式）。

## 目录

```
src/
  api/            http.js（axios 实例、鉴权、错误提示、导出下载）与 index.js（全部接口）
  stores/         auth（登录态）、scope（总管理员的门店切换器）
  router/         路由、菜单定义与权限守卫
  composables/    useTablePage（筛选 + 分页 + 地址栏同步 + 导出）、useIsMobile
  components/     PageTable、BaseChart、MapPicker、StoreForm、MemberDrawer、NeedStore
  layout/         AppLayout（侧栏 + 顶部栏）、SideMenu
  views/          各页面；views/hq 为总部管理页面
  styles/         tokens.css（设计变量与 Element Plus 主题覆盖）、global.css
  chartLabels.js  图表文字（英文）统一出口
```

## 约定

- 数据范围：门店管理员的请求不带 `store_id`；总管理员在顶部门店切换器选中门店后，
  运营接口由 `api/http.js` 的请求拦截器自动附带 `store_id`，选「全部门店」时不带。
- 图表内的文字（标题、坐标轴名、图例）统一为英文并集中在 `src/chartLabels.js`；
  其余界面文字为中文。
- 地图瓦片使用高德（GCJ-02），与后端坐标系一致，需要能访问外网。
