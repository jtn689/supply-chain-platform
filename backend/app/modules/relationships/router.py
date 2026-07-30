"""好友关系路由"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.dependencies import get_current_user
from app.models import User
from app.modules.relationships.schemas import (
    RelationshipCreate,
    RelationshipListParams,
    FriendCheckResponse,
)
from app.modules.relationships.service import relationship_service

router = APIRouter(prefix="/api/v1/relationships", tags=["好友关系"])


@router.post("")
async def create_invitation(
    data: RelationshipCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """发起好友邀请"""
    rel = await relationship_service.create_invitation(
        session,
        requester_tenant_id=user.tenant_id,
        responder_id=data.responder_id,
        note=data.note,
        user_id=user.id,
    )
    await session.commit()
    return {"id": rel.id, "status": rel.status, "message": "邀请已发送"}


@router.get("")
async def list_relationships(
    direction: Optional[str] = Query(None, description="inbound/outbound"),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """好友列表"""
    params = RelationshipListParams(direction=direction, status=status, page=page, page_size=page_size)
    result = await relationship_service.list_relationships(session, user.tenant_id, params)
    return result


@router.get("/check/{tenant_id}")
async def check_friend(
    tenant_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> FriendCheckResponse:
    """检查与指定企业是否为好友"""
    rel = await relationship_service.get_relationship_between(session, user.tenant_id, tenant_id)
    if rel and rel.status == "accepted":
        return FriendCheckResponse(is_friend=True, relationship_id=rel.id, status=rel.status)
    return FriendCheckResponse(
        is_friend=False,
        relationship_id=rel.id if rel else None,
        status=rel.status if rel else None,
    )


@router.get("/{relationship_id}")
async def get_relationship(
    relationship_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """关系详情"""
    rel = await relationship_service.get_by_id(session, relationship_id)
    if not rel:
        raise HTTPException(status_code=404, detail="好友关系不存在")
    # 校验当前用户属于该关系的一方
    if user.tenant_id not in (rel.requester_id, rel.responder_id):
        raise HTTPException(status_code=403, detail="无权查看此关系")
    return {
        "id": rel.id,
        "requester_id": rel.requester_id,
        "responder_id": rel.responder_id,
        "status": rel.status,
        "requested_at": rel.requested_at,
        "responded_at": rel.responded_at,
        "requester_note": rel.requester_note,
        "responder_note": rel.responder_note,
        "created_at": rel.created_at,
    }


@router.post("/{relationship_id}/accept")
async def accept_invitation(
    relationship_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """接受邀请"""
    rel = await relationship_service.get_by_id(session, relationship_id)
    if not rel:
        raise HTTPException(status_code=404, detail="好友关系不存在")
    if user.tenant_id != rel.responder_id:
        raise HTTPException(status_code=403, detail="只有被邀请方可以接受")
    rel = await relationship_service.accept_invitation(session, relationship_id, user.id)
    await session.commit()
    return {"id": rel.id, "status": rel.status, "message": "已接受邀请"}


@router.post("/{relationship_id}/reject")
async def reject_invitation(
    relationship_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """拒绝邀请"""
    rel = await relationship_service.get_by_id(session, relationship_id)
    if not rel:
        raise HTTPException(status_code=404, detail="好友关系不存在")
    if user.tenant_id != rel.responder_id:
        raise HTTPException(status_code=403, detail="只有被邀请方可以拒绝")
    rel = await relationship_service.reject_invitation(session, relationship_id, user.id)
    await session.commit()
    return {"id": rel.id, "status": rel.status, "message": "已拒绝邀请"}


@router.post("/{relationship_id}/block")
async def block_relationship(
    relationship_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """拉黑"""
    rel = await relationship_service.get_by_id(session, relationship_id)
    if not rel:
        raise HTTPException(status_code=404, detail="好友关系不存在")
    if user.tenant_id not in (rel.requester_id, rel.responder_id):
        raise HTTPException(status_code=403, detail="无权操作")
    rel = await relationship_service.block_relationship(session, relationship_id, user.id)
    await session.commit()
    return {"id": rel.id, "status": rel.status, "message": "已拉黑"}
