from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class LoginForm(BaseModel):
    username: str
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    real_name: Optional[str] = None
    phone: Optional[str] = None
    role: str
    is_active: bool

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    username: str
    password: str
    real_name: Optional[str] = None
    phone: Optional[str] = None
    role: str = "staff"

class CommunityOut(BaseModel):
    id: int
    name: str
    address: Optional[str] = None
    total_buildings: int
    total_houses: int
    manager_name: Optional[str] = None
    manager_phone: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class CommunityCreate(BaseModel):
    name: str
    address: Optional[str] = None
    manager_name: Optional[str] = None
    manager_phone: Optional[str] = None

class BuildingOut(BaseModel):
    id: int
    community_id: int
    name: str
    unit_count: int
    floors: int
    houses_per_floor: int
    created_at: datetime
    community: Optional[CommunityOut] = None

    class Config:
        from_attributes = True

class BuildingCreate(BaseModel):
    community_id: int
    name: str
    unit_count: int = 1
    floors: int = 1
    houses_per_floor: int = 4

class HouseOut(BaseModel):
    id: int
    community_id: int
    building_id: int
    unit_no: str
    floor: int
    room_no: str
    area_sqm: Decimal
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    owner_id_card: Optional[str] = None
    is_occupied: bool
    created_at: datetime
    building: Optional[BuildingOut] = None
    community: Optional[CommunityOut] = None

    class Config:
        from_attributes = True

class HouseCreate(BaseModel):
    community_id: int
    building_id: int
    unit_no: str
    floor: int
    room_no: str
    area_sqm: Decimal = Decimal("0")
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    owner_id_card: Optional[str] = None

class FeeItemOut(BaseModel):
    id: int
    name: str
    fee_type: str
    unit_price: Decimal
    unit: str
    billing_cycle: str
    is_active: bool

    class Config:
        from_attributes = True

class FeeItemCreate(BaseModel):
    name: str
    fee_type: str
    unit_price: Decimal = Decimal("0")
    unit: str = "月"
    billing_cycle: str = "monthly"

class BillOut(BaseModel):
    id: int
    bill_no: str
    community_id: int
    house_id: int
    fee_item_id: int
    period_start: datetime
    period_end: datetime
    amount: Decimal
    paid_amount: Decimal
    late_fee: Decimal
    status: str
    due_date: datetime
    paid_at: Optional[datetime] = None
    remark: Optional[str] = None
    house: Optional[HouseOut] = None
    fee_item: Optional[FeeItemOut] = None
    community: Optional[CommunityOut] = None

    class Config:
        from_attributes = True

class BillCreate(BaseModel):
    community_id: int
    house_id: int
    fee_item_id: int
    period_start: datetime
    period_end: datetime
    amount: Decimal
    due_date: datetime
    remark: Optional[str] = None

class PaymentCreate(BaseModel):
    bill_id: int
    amount: Decimal
    payment_method: str = "cash"
    remark: Optional[str] = None

class RepairOrderOut(BaseModel):
    id: int
    order_no: str
    community_id: int
    house_id: int
    reporter_name: Optional[str] = None
    reporter_phone: Optional[str] = None
    category: Optional[str] = None
    description: str
    images: Optional[str] = None
    status: str
    assignee_id: Optional[int] = None
    estimated_cost: Decimal
    actual_cost: Decimal
    completed_at: Optional[datetime] = None
    rating: Optional[int] = None
    feedback: Optional[str] = None
    created_at: datetime
    community: Optional[CommunityOut] = None
    house: Optional[HouseOut] = None
    assignee: Optional[UserOut] = None

    class Config:
        from_attributes = True

class RepairOrderCreate(BaseModel):
    community_id: int
    house_id: int
    reporter_name: Optional[str] = None
    reporter_phone: Optional[str] = None
    category: Optional[str] = None
    description: str
    images: Optional[str] = None

class RepairAssign(BaseModel):
    assignee_id: int
    estimated_cost: Optional[Decimal] = None

class RepairComplete(BaseModel):
    actual_cost: Decimal = Decimal("0")
    rating: Optional[int] = None
    feedback: Optional[str] = None

class AnnouncementOut(BaseModel):
    id: int
    community_id: int
    title: str
    content: str
    is_top: bool
    view_count: int
    publish_at: Optional[datetime] = None
    expire_at: Optional[datetime] = None
    created_at: datetime
    community: Optional[CommunityOut] = None

    class Config:
        from_attributes = True

class AnnouncementCreate(BaseModel):
    community_id: int
    title: str
    content: str
    is_top: bool = False
    publish_at: Optional[datetime] = None
    expire_at: Optional[datetime] = None

class VisitorOut(BaseModel):
    id: int
    community_id: int
    house_id: int
    visitor_name: str
    visitor_phone: Optional[str] = None
    visitor_id_card: Optional[str] = None
    visit_date: datetime
    visit_purpose: Optional[str] = None
    status: str
    checked_in_at: Optional[datetime] = None
    checked_out_at: Optional[datetime] = None
    created_at: datetime
    community: Optional[CommunityOut] = None
    house: Optional[HouseOut] = None

    class Config:
        from_attributes = True

class VisitorCreate(BaseModel):
    community_id: int
    house_id: int
    visitor_name: str
    visitor_phone: Optional[str] = None
    visitor_id_card: Optional[str] = None
    visit_date: datetime
    visit_purpose: Optional[str] = None

class DashboardStats(BaseModel):
    total_communities: int
    total_houses: int
    total_owners: int
    unpaid_bills: int
    total_unpaid_amount: Decimal
    pending_repairs: int
    today_visitors: int

class MonthlyRevenue(BaseModel):
    month: str
    revenue: Decimal

class BillStats(BaseModel):
    status: str
    count: int
    amount: Decimal

class DashboardOut(BaseModel):
    stats: DashboardStats
    monthly_revenue: List[MonthlyRevenue]
    bill_stats: List[BillStats]
    recent_repairs: List[RepairOrderOut]
    announcements: List[AnnouncementOut]

class CommunityActivityCreate(BaseModel):
    community_id: int
    title: str
    description: Optional[str] = None
    activity_location: str
    activity_start_time: datetime
    activity_end_time: datetime
    registration_start_time: datetime
    registration_end_time: datetime
    max_participants: int
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None

class CommunityActivityUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    activity_location: Optional[str] = None
    activity_start_time: Optional[datetime] = None
    activity_end_time: Optional[datetime] = None
    registration_start_time: Optional[datetime] = None
    registration_end_time: Optional[datetime] = None
    max_participants: Optional[int] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    status: Optional[str] = None

class CommunityActivityOut(BaseModel):
    id: int
    community_id: int
    title: str
    description: Optional[str] = None
    activity_location: str
    activity_start_time: datetime
    activity_end_time: datetime
    registration_start_time: datetime
    registration_end_time: datetime
    max_participants: int
    current_participants: int
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    status: str
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    community: Optional[CommunityOut] = None

    class Config:
        from_attributes = True

class ActivityRegistrationCreate(BaseModel):
    activity_id: int
    house_id: Optional[int] = None
    participant_name: str
    participant_phone: str
    participant_count: int = 1
    remark: Optional[str] = None

class ActivityRegistrationOut(BaseModel):
    id: int
    activity_id: int
    user_id: int
    house_id: Optional[int] = None
    participant_name: str
    participant_phone: str
    participant_count: int
    remark: Optional[str] = None
    is_cancelled: bool
    checked_in: bool
    registered_at: datetime
    cancelled_at: Optional[datetime] = None
    checked_in_at: Optional[datetime] = None
    activity: Optional[CommunityActivityOut] = None
    house: Optional[HouseOut] = None
    user: Optional[UserOut] = None

    class Config:
        from_attributes = True

class ActivityRegistrationListOut(BaseModel):
    id: int
    activity_id: int
    user_id: int
    house_id: Optional[int] = None
    participant_name: str
    participant_phone: str
    participant_count: int
    remark: Optional[str] = None
    is_cancelled: bool
    checked_in: bool
    registered_at: datetime
    cancelled_at: Optional[datetime] = None
    checked_in_at: Optional[datetime] = None
    house: Optional[HouseOut] = None

    class Config:
        from_attributes = True
