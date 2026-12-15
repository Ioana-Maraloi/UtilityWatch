import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from app.db.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(254), unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False, default="citizen")  # citizen | dispatcher | admin
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    addresses = relationship("MonitoredAddress", back_populates="user", cascade="all, delete-orphan")
    outages = relationship("Outage", back_populates="creator")
    reports = relationship("CitizenReport", back_populates="user")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class MonitoredAddress(Base):
    __tablename__ = "monitored_addresses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    label = Column(String(50), nullable=False)
    address_text = Column(String(255), nullable=False)
    sector = Column(Integer, nullable=True)
    location = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)

    user = relationship("User", back_populates="addresses")


class Outage(Base):
    __tablename__ = "outages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    utility_type = Column(String(20), nullable=False)   # water | electricity | heating
    outage_type = Column(String(20), nullable=False)    # unplanned | scheduled
    status = Column(String(20), nullable=False, default="active")  # active | scheduled | resolved
    description = Column(Text, nullable=True)
    start_time = Column(DateTime(timezone=True), nullable=False)
    estimated_end_time = Column(DateTime(timezone=True), nullable=True)
    affected_area = Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)

    creator = relationship("User", back_populates="outages")
    reports = relationship("CitizenReport", back_populates="linked_outage")
    notifications = relationship("Notification", back_populates="outage", cascade="all, delete-orphan")


class CitizenReport(Base):
    __tablename__ = "citizen_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    linked_outage_id = Column(UUID(as_uuid=True), ForeignKey("outages.id", ondelete="SET NULL"), nullable=True)
    utility_type = Column(String(20), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="unconfirmed")  # unconfirmed | confirmed | rejected
    reported_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    location = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)

    user = relationship("User", back_populates="reports")
    linked_outage = relationship("Outage", back_populates="reports")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    outage_id = Column(UUID(as_uuid=True), ForeignKey("outages.id", ondelete="CASCADE"), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    sent_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")
    outage = relationship("Outage", back_populates="notifications")