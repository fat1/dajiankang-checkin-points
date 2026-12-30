"""写入演示数据：3 家门店、门店账号、礼品、会员及近 30 天的签到与兑换。

用法（在 backend 目录下，先启动过一次服务以完成建表）：
    .venv\\Scripts\\python -m scripts.seed_demo
仅用于本地演示，重复执行会跳过。
"""

import os
import random
from datetime import timedelta

from sqlalchemy import select

from app.core.errors import BusinessError
from app.core.security import hash_password
from app.core.timeutil import now_cn
from app.db import SessionLocal
from app.models import ROLE_STORE, AdminUser, Gift, Member, Store
from app.services import redeem
from app.services.checkin import perform_checkin

STORES = [
    ("康悦养生馆（人民广场店）", "上海市黄浦区南京西路 100 号", "021-60001001", 31.2304, 121.4737, 100, 10),
    ("康悦养生馆（徐家汇店）", "上海市徐汇区肇嘉浜路 1000 号", "021-60001002", 31.1956, 121.4365, 150, 10),
    ("康悦养生馆（陆家嘴店）", "上海市浦东新区世纪大道 88 号", "021-60001003", 31.2352, 121.5057, 80, 15),
]
GIFTS = [
    ("艾草泡脚包", "精选艾草，10 包装", 30, 200),
    ("便携保温杯", "316 不锈钢内胆，500ml", 80, 60),
    ("肩颈按摩仪", "热敷揉捏，三档调节", 300, 15),
    ("体质检测体验券", "到店免费体验一次", 50, 100),
]
NICKNAMES = ["王阿姨", "李叔", "陈女士", "张先生", "刘姐", "赵老师", "孙大哥", "周小姐", "吴阿姨", "郑先生", "钱女士", "冯叔"]


def main() -> None:
    """写入演示数据。"""
    random.seed(7)
    # 部署到公网演示时通过环境变量指定门店账号密码，避免使用弱口令
    store_password = os.environ.get("DEMO_STORE_PASSWORD", "store123")
    with SessionLocal() as db:
        if db.scalar(select(Store)) is not None:
            print("已存在门店数据，跳过。")
            return

        stores = []
        for index, (name, address, phone, lat, lng, radius, points) in enumerate(STORES, start=1):
            store = Store(
                name=name, address=address, phone=phone, latitude=lat, longitude=lng, radius_m=radius, points_per_checkin=points
            )
            db.add(store)
            db.flush()
            db.add(
                AdminUser(
                    username=f"store{index}", password_hash=hash_password(store_password), role=ROLE_STORE, store_id=store.id
                )
            )
            for gift_name, description, cost, stock in GIFTS:
                db.add(Gift(store_id=store.id, name=gift_name, description=description, points_cost=cost, stock=stock))
            stores.append(store)

        members = [
            Member(openid=f"demo_{index}", nickname=nickname, phone=f"1380000{index:04d}")
            for index, nickname in enumerate(NICKNAMES, start=1)
        ]
        db.add_all(members)
        db.commit()

        now = now_cn()
        for days_ago in range(29, -1, -1):
            moment = (now - timedelta(days=days_ago)).replace(hour=random.randint(9, 17), minute=random.randint(0, 59))
            for member in members:
                if random.random() > 0.45:
                    continue
                store = random.choice(stores)
                # 约一成请求模拟在店外发起，生成失败记录
                offset = 0.01 if random.random() < 0.1 else random.uniform(-0.0003, 0.0003)
                perform_checkin(db, member, store.id, store.latitude + offset, store.longitude, 25.0, now=moment)

        gifts = db.scalars(select(Gift)).all()
        admins = {admin.store_id: admin for admin in db.scalars(select(AdminUser).where(AdminUser.role == ROLE_STORE))}
        order_count = 0
        for member in members:
            for gift in random.sample(gifts, 4):
                try:
                    order = redeem.create_order(db, member, gift.id)
                except BusinessError:
                    continue
                order_count += 1
                roll = random.random()
                if roll < 0.5:
                    redeem.verify_order(db, order.id, order.store_id, admins[order.store_id])
                elif roll < 0.6:
                    redeem.void_order(db, order.id, order.store_id, admins[order.store_id])

        print(f"完成：{len(stores)} 家门店、{len(members)} 个会员、{order_count} 笔兑换订单。")
        print("门店账号 store1 / store2 / store3，密码见 DEMO_STORE_PASSWORD（未设置时为 store123）。")


if __name__ == "__main__":
    main()
