"""Account-owned laboratory settings, separate from the shared reaction library."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.chemistry.paths import compound
from app.chemistry.splice import SpliceError
from app.core.auth import get_current_user
from app.core.response import api_error, api_success
from app.database import engine, get_chemistry_session
from app.models import Laboratory, User
from app.services.path_service import plan_splice

router = APIRouter(prefix="/laboratory")
Kind = Literal["equipment", "inputs", "reagents", "solvents", "catalysts"]
STALE = "实验室档案已更新，请刷新页面后重试。"


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Stock(Settings):
    kind: Kind
    name: str = Field(min_length=1, max_length=120)
    quantity: float = Field(ge=0, le=1e12)
    unit: Literal["台", "g", "mg", "kg", "mL", "L", "mol", "mmol", "瓶", "份"]
    enabled: bool = True

    @model_validator(mode="after")
    def validate_item(self):
        if not compound(self.name) or self.name in {"无", "不使用"} or any(c in self.name for c in "；;、\n"):
            raise ValueError("请逐项填写有效名称")
        if self.kind == "equipment" and (self.unit != "台" or not self.quantity.is_integer()):
            raise ValueError("设备数应为整数台")
        return self


class Profile(Settings):
    revision: int = Field(ge=0)
    name: str = Field(min_length=1, max_length=60)
    min_temperature: float | None = Field(default=None, ge=-100, le=1000)
    max_temperature: float | None = Field(default=None, ge=-100, le=1000)
    max_time_hours: float | None = Field(default=None, gt=0, le=1000)
    enforce: list[Kind] = Field(max_length=5)
    items: list[Stock] = Field(max_length=300)

    @model_validator(mode="after")
    def validate_profile(self):
        if self.min_temperature is not None and self.max_temperature is not None and self.min_temperature > self.max_temperature:
            raise ValueError("最低温度超过最高温度")
        if len(set(self.enforce)) != len(self.enforce):
            raise ValueError("核对类别重复")
        if len({(i.kind, i.name) for i in self.items}) != len(self.items):
            raise ValueError("同一类别下的名称不能重复")
        return self

    def limits(self):
        values = self.model_dump(include={"min_temperature", "max_temperature", "max_time_hours"}, exclude_none=True)
        for kind in self.enforce:
            values["stock_" + kind] = [i.name for i in self.items if i.kind == kind and i.enabled and i.quantity > 0]
        return values


class ProfilePlan(Settings):
    profile_revision: int = Field(gt=0)
    query: str = Field(min_length=1, max_length=500)
    starting_material: str | None = Field(default=None, max_length=200)
    max_hops: int = Field(default=5, ge=2, le=5)
    min_yield: float | None = Field(default=None, ge=0, le=100)


def owner(user: dict = Depends(get_current_user)) -> int:
    with Session(engine) as session:
        account = session.get(User, user["uid"])
        if not account or not account.is_active or account.username != user.get("sub"):
            raise HTTPException(401, "请重新登录")
        return account.id


def read_profile(uid):
    with Session(engine) as session:
        row = session.get(Laboratory, uid)
        return Profile.model_validate_json(row.content) if row else None


@router.get("")
def get_profile(uid: int = Depends(owner)):
    profile = read_profile(uid)
    response = api_success("实验室档案", profile.model_dump() if profile else None)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.put("")
def save_profile(data: Profile, uid: int = Depends(owner)):
    updated = data.model_copy(update={"revision": data.revision + 1})
    values = dict(revision=updated.revision, content=updated.model_dump_json())
    with Session(engine) as session:
        if data.revision == 0:
            session.add(Laboratory(user_id=uid, **values))
        else:
            result = session.execute(update(Laboratory).where(
                Laboratory.user_id == uid, Laboratory.revision == data.revision).values(**values))
            if not result.rowcount:
                return api_error(STALE, status_code=409)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return api_error(STALE, status_code=409)
    return api_success("已保存实验室档案", updated.model_dump())


@router.post("/plan")
def use_profile(data: ProfilePlan, uid: int = Depends(owner),
                session: Session = Depends(get_chemistry_session)):
    profile = read_profile(uid)
    if not profile or profile.revision != data.profile_revision:
        return api_error(STALE, status_code=409)
    target, start = compound(data.query), compound(data.starting_material)
    if not target or (data.starting_material and not start) or start == target:
        return api_error("请核对起始原料和目标产物。", status_code=422)
    limits = profile.limits()
    if data.min_yield is not None:
        limits["min_yield"] = data.min_yield
    try:
        result = plan_splice(session, dataset="library", splice=None, target=target, start=start,
                             max_hops=data.max_hops, filters=limits, top_n=8)
    except SpliceError as exc:
        return api_error(str(exc), status_code=422)
    result["profile"] = {"name": profile.name, "revision": profile.revision}
    # The report needs the list of active checks, not the complete inventory.
    for field in list(result["filters"]):
        if field.startswith("stock_"):
            result["filters"][field] = True
    return api_success("已按实验室档案核对", result)
