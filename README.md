# 大健康多门店签到积分兑换系统

用户到店后在微信小程序定位签到获得积分，用积分兑换门店礼品并到店核销；门店后台管理本店数据，总部后台统筹全部门店。

## 在线演示

管理后台示例：<http://47.245.132.254:8088/>

| 角色 | 试用账号 | 密码 |
|---|---|---|
| 总管理员（总部后台） | `admin` | `6cb893a6a0dd` |
| 门店管理员（门店后台） | `store1` / `store2` / `store3` | `626c5ffc9173` |

演示环境里的门店、会员和订单都是脚本生成的虚构数据。账号为公共试用，请不要修改密码，也不要录入真实个人信息。

## 界面截图

| | |
|---|---|
| **登录**<br>![登录](docs/screenshots/login.png) | **数据看板**<br>![数据看板](docs/screenshots/dashboard.png) |
| **签到记录**<br>![签到记录](docs/screenshots/checkins.png) | **兑换订单与核销**<br>![兑换订单与核销](docs/screenshots/orders.png) |
| **数据报表**<br>![数据报表](docs/screenshots/reports.png) | **总部门店管理**<br>![总部门店管理](docs/screenshots/hq-stores.png) |

截图中的数据均为演示脚本生成。

## 目录

| 目录 | 内容 | 技术 |
|---|---|---|
| `backend/` | 接口服务 | Python 3.10+、FastAPI、SQLAlchemy 2.0、Alembic |
| `admin-web/` | 门店后台 + 总部后台（同一项目，按角色显示菜单） | Vue 3、Element Plus、ECharts |
| `miniprogram/` | 用户端微信小程序 | 微信原生 |

## 本地启动

```powershell
# 1. 后端（首次）
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env          # 按需修改

# 2. 启动后端：启动时自动执行数据库迁移，并创建总管理员 admin / admin123
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
# 接口文档：http://127.0.0.1:8000/docs

# 3. 可选：写入演示数据（3 家门店、门店账号 store1~3 / store123）
.\.venv\Scripts\python -m scripts.seed_demo

# 4. 管理后台
cd ..\admin-web
npm install
npm run dev

# 5. 小程序：用微信开发者工具导入 miniprogram 目录，详见 miniprogram/README.md
```

运行测试：`cd backend; .\.venv\Scripts\python -m pytest -q`

## 关键业务规则

- **积分按门店独立**：会员在每家门店各有一个积分账户，A 店积分只能兑 A 店礼品。
- **签到校验顺序**：门店启用 -> 签到开关 -> 活动时间 -> 定位精度 -> 是否在半径内 -> 每日上限 -> 单用户每日跨门店总上限 -> 每周上限。成功与失败都会留下签到记录。
- **规则模式**：总部可选「全局统一规则」（所有门店用全局半径/积分/频次）或「各门店自定义规则」。
- **数据隔离**：门店管理员的数据范围取自登录令牌，前端传入其他门店 id 无效；总管理员可指定门店或查看全部。
- **兑换**：扣库存与扣积分为带条件的原子更新，不会超兑；订单作废时退回积分与库存。
- **时间口径**：全部按北京时间自然日/自然周（周一起）。

## 上线前必须处理

- `backend/.env`：`JWT_SECRET` 改为随机长字符串；`DATABASE_URL` 改为 MySQL；配置 `WECHAT_APPID`、`WECHAT_SECRET`（留空时小程序登录为开发模式，任何人都可冒充任意用户）；修改初始管理员密码；`CORS_ORIGINS` 改为后台实际域名。
- 小程序：`config.js` 置空 `devCode`、改为已备案 HTTPS 域名；在小程序后台申请 `getLocation` 接口权限并配置隐私协议。
- 手机号授权需企业主体认证的小程序，且微信按次收费，默认关闭。

## 已知限制

- 微信小程序没有可靠的虚拟定位检测接口，当前通过定位精度、签到半径和频次限制降低作弊风险，无法完全识别虚拟定位。
- 积分有效期/清零目前只保存配置，尚未实现自动过期（二期）。

## 联系作者

微信：`iamfat1`
