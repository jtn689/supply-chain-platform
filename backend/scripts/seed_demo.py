"""Demo 数据填充脚本
运行: cd backend && python3.12 -m scripts.seed_demo
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import init_db, async_session_factory, engine
from app.common.mixins import Base
from app.models import (
    Tenant, User, Role, Permission, RolePermission, Relationship,
    Product, InventoryItem, InventoryVisibility, Order, OrderItem,
    OrderStatusLog, DealRecord, Price, BOMNode, BOMItem,
    PartSupplierMapping, NotificationConfig,
)
from app.modules.users.service import ensure_permissions_and_roles
from app.modules.users.security import hash_password
from sqlalchemy import select, or_, and_
from datetime import datetime, timezone
import uuid


async def seed():
    # 初始化
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        await ensure_permissions_and_roles(session)
        await session.commit()
        print("✅ 权限和角色初始化完成")

        # === 1. 创建3个企业 ===
        tenants = []
        for name, short, industry in [
            ("华南五金制造厂", "华南五金", "五金制造"),
            ("东方螺丝供应商", "东方螺丝", "紧固件"),
            ("北方钢材加工厂", "北方钢材", "钢材加工"),
        ]:
            t = Tenant(name=name, short_name=short, industry=industry, status="active")
            session.add(t)
            await session.flush()
            tenants.append(t)

        # 获取角色
        admin_role = (await session.execute(
            select(Role).where(Role.name == "tenant_admin", Role.tenant_id.is_(None))
        )).scalar_one()
        emp_role = (await session.execute(
            select(Role).where(Role.name == "employee", Role.tenant_id.is_(None))
        )).scalar_one()

        # === 2. 创建用户 ===
        users = []
        user_data = [
            ("boss_hua", "华南老板", tenants[0].id, admin_role.id),
            ("mgr_hua", "华南生产经理", tenants[0].id, emp_role.id),
            ("boss_dong", "东方老板", tenants[1].id, admin_role.id),
            ("boss_bei", "北方老板", tenants[2].id, admin_role.id),
        ]
        for username, display, tenant_id, role_id in user_data:
            u = User(
                tenant_id=tenant_id, username=username,
                password_hash=hash_password("123456"),
                display_name=display, role_id=role_id, status="active",
            )
            session.add(u)
            users.append(u)
        await session.flush()
        print(f"✅ 创建 {len(users)} 个用户")

        # === 3. 好友关系 ===
        # 华南 ↔ 东方
        rel1 = Relationship(requester_id=tenants[0].id, responder_id=tenants[1].id,
                            status="accepted", responded_at=datetime.now(timezone.utc))
        # 华南 ↔ 北方
        rel2 = Relationship(requester_id=tenants[0].id, responder_id=tenants[2].id,
                            status="accepted", responded_at=datetime.now(timezone.utc))
        # 东方 ↔ 北方
        rel3 = Relationship(requester_id=tenants[1].id, responder_id=tenants[2].id,
                            status="accepted", responded_at=datetime.now(timezone.utc))
        for r in [rel1, rel2, rel3]:
            session.add(r)
        await session.flush()
        print("✅ 创建好友关系")

        # === 4. 产品和库存 ===
        # 东方螺丝供应商的产品
        products = {}
        for name, sku, cat, is_root in [
            ("M8螺栓", "M8-BOLT", "紧固件", False),
            ("M8螺母", "M8-NUT", "紧固件", False),
            ("M8垫片", "M8-WASHER", "紧固件", False),
            ("M8法兰组件", "M8-FLANGE-ASSY", "组件", True),  # BOM 根节点
        ]:
            p = Product(tenant_id=tenants[1].id, name=name, sku=sku,
                        category=cat, unit="件", is_bom_root=is_root)
            session.add(p)
            products[name] = p
        await session.flush()

        # 库存
        for name, qty, safety in [("M8螺栓", 5000, 1000), ("M8螺母", 3000, 800), ("M8垫片", 2000, 500)]:
            inv = InventoryItem(tenant_id=tenants[1].id, product_id=products[name].id,
                                quantity=qty, safety_stock=safety, warehouse="A仓",
                                location=f"A-0{list(products.keys()).index(name)+1}", status="normal")
            session.add(inv)

        # 华南的产品
        hua_prod = Product(tenant_id=tenants[0].id, name="五金工具箱", sku="TOOL-BOX-001",
                           category="成品", unit="套", is_bom_root=True)
        session.add(hua_prod)
        await session.flush()
        print("✅ 创建产品和库存")

        # === 5. BOM ===
        # M8法兰组件 = 4×M8螺栓 + 2×M8螺母 + 2×M8垫片
        bom = BOMNode(tenant_id=tenants[1].id, root_product_id=products["M8法兰组件"].id,
                      version="1.0", description="M8法兰组件BOM", is_active=True)
        session.add(bom)
        await session.flush()

        for prod, qty, is_leaf in [
            (products["M8螺栓"], 4, True),
            (products["M8螺母"], 2, True),
            (products["M8垫片"], 2, True),
        ]:
            item = BOMItem(bom_node_id=bom.id, parent_item_id=None,
                           component_product_id=prod.id, quantity=qty, unit="件",
                           level=1, is_leaf=is_leaf)
            session.add(item)
        await session.flush()
        print("✅ 创建 BOM")

        # === 6. 零件-供应商映射 ===
        # 东方的 M8螺栓 从 北方钢材 进货
        psm = PartSupplierMapping(tenant_id=tenants[1].id,
                                  product_id=products["M8螺栓"].id,
                                  supplier_tenant_id=tenants[2].id,
                                  priority=1, quota_ratio=1.0, lead_time_days=3)
        session.add(psm)
        await session.flush()
        print("✅ 创建供应商映射")

        # === 7. 价格 ===
        for prod, cost, display in [
            (products["M8螺栓"], 0.15, 0.25),
            (products["M8螺母"], 0.08, 0.15),
            (products["M8垫片"], 0.05, 0.10),
        ]:
            session.add(Price(tenant_id=tenants[1].id, product_id=prod.id,
                              price_type="cost", amount=cost))
            session.add(Price(tenant_id=tenants[1].id, product_id=prod.id,
                              price_type="display", amount=display))
        await session.flush()
        print("✅ 创建价格")

        # === 8. 通知配置 ===
        # 华南：新订单通知给老板和生产经理
        for uid, label in [(users[0].id, "老板"), (users[1].id, "生产经理")]:
            session.add(NotificationConfig(
                tenant_id=tenants[0].id, event_type="order_created",
                channel="inapp", receiver_user_id=uid, receiver_role_label=label,
            ))
        # 东方：新订单通知给老板
        session.add(NotificationConfig(
            tenant_id=tenants[1].id, event_type="order_created",
            channel="inapp", receiver_user_id=users[2].id, receiver_role_label="老板",
        ))
        # 东方：订单确认通知给老板
        session.add(NotificationConfig(
            tenant_id=tenants[1].id, event_type="order_confirmed",
            channel="inapp", receiver_user_id=users[2].id, receiver_role_label="老板",
        ))
        await session.flush()
        print("✅ 创建通知配置")

        # === 9. 订单 ===
        order = Order(
            order_no="ORD-DEMO-001",
            buyer_tenant_id=tenants[0].id, seller_tenant_id=tenants[1].id,
            status="completed", total_amount=25.0, note="Demo 订单",
            created_by=users[0].id, confirmed_by=users[2].id,
            completed_at=datetime.now(timezone.utc),
        )
        session.add(order)
        await session.flush()

        session.add(OrderItem(order_id=order.id, product_id=products["M8螺栓"].id,
                              quantity=100, unit_price=0.25, subtotal=25.0))
        await session.flush()

        # 成交记录
        for tenant_id, partner_id, direction in [
            (tenants[0].id, tenants[1].id, "buy"),
            (tenants[1].id, tenants[0].id, "sell"),
        ]:
            session.add(DealRecord(
                tenant_id=tenant_id, order_id=order.id, partner_tenant_id=partner_id,
                direction=direction, product_summary="M8螺栓 x 100件",
                total_amount=25.0, completed_at=datetime.now(timezone.utc),
                rank_score=datetime.now(timezone.utc).timestamp(),
            ))
        await session.commit()
        print("✅ 创建 Demo 订单和成交记录")
        print("\n🎉 Demo 数据填充完成！")
        print("=" * 50)
        print("登录账号:")
        for u, p in [("boss_hua", "华南老板"), ("boss_dong", "东方老板"), ("boss_bei", "北方老板")]:
            print(f"  用户名: {u}  密码: 123456  ({p})")
        print("=" * 50)


if __name__ == "__main__":
    asyncio.run(seed())
