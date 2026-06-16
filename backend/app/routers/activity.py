from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import io
import csv
from app.core.database import get_db
from app.models.models import CommunityActivity, ActivityRegistration, ActivityStatus, User
from app.schemas.schemas import (
    CommunityActivityCreate, CommunityActivityUpdate, CommunityActivityOut,
    ActivityRegistrationCreate, ActivityRegistrationListOut
)
from app.routers.auth import get_current_user, require_role

router = APIRouter()

def update_activity_status(activity: CommunityActivity, now: datetime):
    if activity.status in [ActivityStatus.CANCELLED, ActivityStatus.COMPLETED]:
        return
    if now < activity.registration_start_time:
        activity.status = ActivityStatus.DRAFT
    elif activity.registration_start_time <= now <= activity.registration_end_time:
        activity.status = ActivityStatus.REGISTERING
    elif activity.registration_end_time < now < activity.activity_start_time:
        activity.status = ActivityStatus.REGISTRATION_CLOSED
    elif activity.activity_start_time <= now <= activity.activity_end_time:
        activity.status = ActivityStatus.ONGOING
    elif now > activity.activity_end_time:
        activity.status = ActivityStatus.COMPLETED

@router.get("", response_model=List[CommunityActivityOut])
def list_activities(
    community_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    now = datetime.now()
    activities = db.query(CommunityActivity).all()
    for a in activities:
        update_activity_status(a, now)
    db.commit()

    q = db.query(CommunityActivity).order_by(CommunityActivity.created_at.desc())
    if community_id:
        q = q.filter(CommunityActivity.community_id == community_id)
    if status:
        q = q.filter(CommunityActivity.status == status)
    return q.all()

@router.get("/{activity_id}", response_model=CommunityActivityOut)
def get_activity(activity_id: int, db: Session = Depends(get_db)):
    now = datetime.now()
    activity = db.query(CommunityActivity).filter(CommunityActivity.id == activity_id).first()
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")
    update_activity_status(activity, now)
    db.commit()
    db.refresh(activity)
    return activity

@router.post("", response_model=CommunityActivityOut)
def create_activity(
    data: CommunityActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = require_role("admin", "manager", "staff")
):
    if data.activity_start_time >= data.activity_end_time:
        raise HTTPException(status_code=400, detail="活动开始时间必须早于结束时间")
    if data.registration_start_time >= data.registration_end_time:
        raise HTTPException(status_code=400, detail="报名开始时间必须早于结束时间")
    if data.registration_end_time > data.activity_start_time:
        raise HTTPException(status_code=400, detail="报名结束时间不能晚于活动开始时间")
    if data.max_participants <= 0:
        raise HTTPException(status_code=400, detail="人数上限必须大于0")

    activity = CommunityActivity(**data.dict())
    activity.created_by = current_user.id
    now = datetime.now()
    update_activity_status(activity, now)
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return activity

@router.put("/{activity_id}", response_model=CommunityActivityOut)
def update_activity(
    activity_id: int,
    data: CommunityActivityUpdate,
    db: Session = Depends(get_db),
    _: User = require_role("admin", "manager", "staff")
):
    activity = db.query(CommunityActivity).filter(CommunityActivity.id == activity_id).first()
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")

    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(activity, key, value)

    if "max_participants" in update_data and activity.current_participants > activity.max_participants:
        raise HTTPException(status_code=400, detail="人数上限不能小于当前已报名人数")

    now = datetime.now()
    update_activity_status(activity, now)
    db.commit()
    db.refresh(activity)
    return activity

@router.delete("/{activity_id}")
def delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    _: User = require_role("admin", "manager")
):
    activity = db.query(CommunityActivity).filter(CommunityActivity.id == activity_id).first()
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")
    db.delete(activity)
    db.commit()
    return {"message": "删除成功"}

@router.post("/{activity_id}/register", response_model=ActivityRegistrationListOut)
def register_activity(
    activity_id: int,
    data: ActivityRegistrationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.now()
    activity = db.query(CommunityActivity).filter(CommunityActivity.id == activity_id).first()
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")

    update_activity_status(activity, now)
    if activity.status != ActivityStatus.REGISTERING:
        raise HTTPException(status_code=400, detail="当前不在报名时间范围内")

    existing = db.query(ActivityRegistration).filter(
        ActivityRegistration.activity_id == activity_id,
        ActivityRegistration.user_id == current_user.id,
        ActivityRegistration.is_cancelled == False
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="您已报名此活动，请勿重复报名")

    if activity.current_participants + data.participant_count > activity.max_participants:
        remaining = activity.max_participants - activity.current_participants
        raise HTTPException(status_code=400, detail=f"名额不足，剩余名额：{remaining}")

    registration = ActivityRegistration(**data.dict())
    registration.user_id = current_user.id
    registration.activity_id = activity_id

    activity.current_participants += data.participant_count
    db.add(registration)
    db.commit()
    db.refresh(registration)
    return registration

@router.post("/registrations/{registration_id}/cancel")
def cancel_registration(
    registration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.now()
    registration = db.query(ActivityRegistration).filter(
        ActivityRegistration.id == registration_id,
        ActivityRegistration.user_id == current_user.id
    ).first()
    if not registration:
        raise HTTPException(status_code=404, detail="报名记录不存在")
    if registration.is_cancelled:
        raise HTTPException(status_code=400, detail="该报名已取消")

    activity = registration.activity
    update_activity_status(activity, now)
    if now > activity.registration_end_time:
        raise HTTPException(status_code=400, detail="报名已截止，无法取消")

    registration.is_cancelled = True
    registration.cancelled_at = now
    activity.current_participants -= registration.participant_count
    if activity.current_participants < 0:
        activity.current_participants = 0
    db.commit()
    return {"message": "取消成功"}

@router.get("/{activity_id}/registrations", response_model=List[ActivityRegistrationListOut])
def list_activity_registrations(
    activity_id: int,
    include_cancelled: bool = Query(False, description="是否包含已取消的报名"),
    db: Session = Depends(get_db),
    _: User = require_role("admin", "manager", "staff")
):
    activity = db.query(CommunityActivity).filter(CommunityActivity.id == activity_id).first()
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")

    q = db.query(ActivityRegistration).filter(ActivityRegistration.activity_id == activity_id)
    if not include_cancelled:
        q = q.filter(ActivityRegistration.is_cancelled == False)
    q = q.order_by(ActivityRegistration.registered_at.desc())
    return q.all()

@router.get("/registrations/my", response_model=List[ActivityRegistrationListOut])
def list_my_registrations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.now()
    registrations = db.query(ActivityRegistration).filter(
        ActivityRegistration.user_id == current_user.id
    ).all()
    for r in registrations:
        update_activity_status(r.activity, now)
    db.commit()
    return db.query(ActivityRegistration).filter(
        ActivityRegistration.user_id == current_user.id
    ).order_by(ActivityRegistration.registered_at.desc()).all()

@router.get("/{activity_id}/export")
def export_activity_registrations(
    activity_id: int,
    db: Session = Depends(get_db),
    _: User = require_role("admin", "manager", "staff")
):
    now = datetime.now()
    activity = db.query(CommunityActivity).filter(CommunityActivity.id == activity_id).first()
    if not activity:
        raise HTTPException(status_code=404, detail="活动不存在")

    update_activity_status(activity, now)
    db.commit()
    db.refresh(activity)

    if activity.status != ActivityStatus.COMPLETED:
        status_map = {
            ActivityStatus.DRAFT: "草稿",
            ActivityStatus.REGISTERING: "报名中",
            ActivityStatus.REGISTRATION_CLOSED: "报名截止",
            ActivityStatus.ONGOING: "进行中",
            ActivityStatus.CANCELLED: "已取消"
        }
        current_status_text = status_map.get(activity.status, activity.status)
        raise HTTPException(status_code=400, detail=f"当前活动状态为「{current_status_text}」，仅已结束的活动可导出参与名单")

    registrations = db.query(ActivityRegistration).filter(
        ActivityRegistration.activity_id == activity_id,
        ActivityRegistration.is_cancelled == False
    ).order_by(ActivityRegistration.registered_at.asc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['序号', '姓名', '联系电话', '参与人数', '房屋信息', '备注', '报名时间', '签到状态', '签到时间'])

    for idx, r in enumerate(registrations, 1):
        house_info = ''
        if r.house:
            b = r.house.building
            if b:
                house_info = f"{b.name}{r.house.unit_no}{r.house.floor}层{r.house.room_no}"
            else:
                house_info = f"{r.house.unit_no}-{r.house.room_no}"
        writer.writerow([
            idx,
            r.participant_name,
            r.participant_phone,
            r.participant_count,
            house_info,
            r.remark or '',
            r.registered_at.strftime('%Y-%m-%d %H:%M:%S') if r.registered_at else '',
            '已签到' if r.checked_in else '未签到',
            r.checked_in_at.strftime('%Y-%m-%d %H:%M:%S') if r.checked_in_at else ''
        ])

    output.seek(0)
    filename = f"activity_{activity_id}_participants_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.post("/registrations/{registration_id}/checkin", response_model=ActivityRegistrationListOut)
def checkin_registration(
    registration_id: int,
    db: Session = Depends(get_db),
    _: User = require_role("admin", "manager", "staff")
):
    registration = db.query(ActivityRegistration).filter(ActivityRegistration.id == registration_id).first()
    if not registration:
        raise HTTPException(status_code=404, detail="报名记录不存在")
    if registration.is_cancelled:
        raise HTTPException(status_code=400, detail="该报名已取消")
    if registration.checked_in:
        raise HTTPException(status_code=400, detail="已签到，请勿重复操作")

    registration.checked_in = True
    registration.checked_in_at = datetime.now()
    db.commit()
    db.refresh(registration)
    return registration
