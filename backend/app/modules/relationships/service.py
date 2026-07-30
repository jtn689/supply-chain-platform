"""好友关系服务层"""
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Relationship, Tenant
from app.exceptions import NotFoundError, ConflictError, ForbiddenError
from app.common.utils import PageResult, make_page_result
from app.modules.relationships.schemas import RelationshipListParams


class RelationshipService:
    """好友关系（供应链上下游）服务"""

    async def create_invitation(
        self,
        session: AsyncSession,
        requester_tenant_id: str,
        responder_id: str,
        note: Optional[str],
        user_id: str,
    ) -> Relationship:
        """发起好友邀请"""
        if requester_tenant_id == responder_id:
            raise ConflictError("不能向自己发起邀请")

        # 双向检查是否已存在关系
        existing = await self.get_relationship_between(session, requester_tenant_id, responder_id)
        if existing:
            if existing.status == "pending":
                raise ConflictError("已有待处理的邀请")
            elif existing.status == "accepted":
                raise ConflictError("已经是好友关系")
            elif existing.status == "blocked":
                raise ConflictError("该关系已被拉黑")
            else:
                raise ConflictError("已存在关系记录")

        # 校验对方企业存在
        result = await session.execute(select(Tenant).where(Tenant.id == responder_id))
        if not result.scalar_one_or_none():
            raise NotFoundError("目标企业不存在")

        rel = Relationship(
            requester_id=requester_tenant_id,
            responder_id=responder_id,
            status="pending",
            requester_note=note,
        )
        session.add(rel)
        await session.flush()
        return rel

    async def accept_invitation(
        self,
        session: AsyncSession,
        relationship_id: str,
        user_id: str,
    ) -> Relationship:
        """接受邀请"""
        rel = await self.get_by_id(session, relationship_id)
        if not rel:
            raise NotFoundError("好友关系不存在")
        if rel.status != "pending":
            raise ConflictError(f"当前状态为 {rel.status}，无法接受")
        rel.status = "accepted"
        rel.responded_at = datetime.now(timezone.utc)
        await session.flush()
        return rel

    async def reject_invitation(
        self,
        session: AsyncSession,
        relationship_id: str,
        user_id: str,
    ) -> Relationship:
        """拒绝邀请"""
        rel = await self.get_by_id(session, relationship_id)
        if not rel:
            raise NotFoundError("好友关系不存在")
        if rel.status != "pending":
            raise ConflictError(f"当前状态为 {rel.status}，无法拒绝")
        rel.status = "rejected"
        rel.responded_at = datetime.now(timezone.utc)
        await session.flush()
        return rel

    async def block_relationship(
        self,
        session: AsyncSession,
        relationship_id: str,
        user_id: str,
    ) -> Relationship:
        """拉黑"""
        rel = await self.get_by_id(session, relationship_id)
        if not rel:
            raise NotFoundError("好友关系不存在")
        rel.status = "blocked"
        rel.responded_at = datetime.now(timezone.utc)
        await session.flush()
        return rel

    async def list_relationships(
        self,
        session: AsyncSession,
        tenant_id: str,
        params: RelationshipListParams,
    ) -> PageResult:
        """好友列表（支持 direction / status 筛选）"""
        conditions = []
        if params.direction == "outbound":
            conditions.append(Relationship.requester_id == tenant_id)
        elif params.direction == "inbound":
            conditions.append(Relationship.responder_id == tenant_id)
        else:
            conditions.append(
                or_(
                    Relationship.requester_id == tenant_id,
                    Relationship.responder_id == tenant_id,
                )
            )

        if params.status:
            conditions.append(Relationship.status == params.status)

        base_filter = and_(*conditions) if conditions else None

        # 总数
        count_q = select(func.count(Relationship.id))
        if base_filter is not None:
            count_q = count_q.where(base_filter)
        total = (await session.execute(count_q)).scalar() or 0

        # 列表（关联企业名）
        t1 = Tenant.__table__.alias("t_req")
        t2 = Tenant.__table__.alias("t_res")
        list_q = (
            select(
                Relationship,
                t1.c.name.label("requester_name"),
                t2.c.name.label("responder_name"),
            )
            .select_from(Relationship)
            .join(t1, t1.c.id == Relationship.requester_id, isouter=True)
            .join(t2, t2.c.id == Relationship.responder_id, isouter=True)
        )
        if base_filter is not None:
            list_q = list_q.where(base_filter)
        list_q = list_q.order_by(Relationship.created_at.desc()).offset(params.offset).limit(params.limit)

        result = await session.execute(list_q)
        items = []
        for row in result.all():
            rel = row[0]
            items.append({
                "id": rel.id,
                "requester_id": rel.requester_id,
                "responder_id": rel.responder_id,
                "status": rel.status,
                "requested_at": rel.requested_at,
                "responded_at": rel.responded_at,
                "requester_note": rel.requester_note,
                "responder_note": rel.responder_note,
                "created_at": rel.created_at,
                "requester_name": row[1],
                "responder_name": row[2],
            })
        return make_page_result(items, total, params)

    async def get_by_id(self, session: AsyncSession, relationship_id: str) -> Optional[Relationship]:
        """根据 ID 获取关系"""
        result = await session.execute(select(Relationship).where(Relationship.id == relationship_id))
        return result.scalar_one_or_none()

    async def get_relationship_between(
        self,
        session: AsyncSession,
        tenant_a: str,
        tenant_b: str,
    ) -> Optional[Relationship]:
        """查 A→B 或 B→A 的关系"""
        result = await session.execute(
            select(Relationship).where(
                or_(
                    and_(Relationship.requester_id == tenant_a, Relationship.responder_id == tenant_b),
                    and_(Relationship.requester_id == tenant_b, Relationship.responder_id == tenant_a),
                )
            )
        )
        return result.scalar_one_or_none()

    async def are_friends(self, session: AsyncSession, tenant_a: str, tenant_b: str) -> bool:
        """是否为好友（accepted 状态）"""
        rel = await self.get_relationship_between(session, tenant_a, tenant_b)
        return rel is not None and rel.status == "accepted"


relationship_service = RelationshipService()
