import datetime
from sqlalchemy import (
    Column, Integer, BigInteger, String, Boolean, Float, DateTime, ForeignKey,
    UniqueConstraint
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    full_name = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    role = Column(String, default="passenger")  # passenger, driver, admin
    language = Column(String, default="uz")      # uz, ru, en
    is_blocked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    driver_profile = relationship("Driver", back_populates="user", uselist=False)
    orders_as_passenger = relationship("Order", back_populates="passenger")
    ratings_given = relationship("Rating", foreign_keys="[Rating.from_user_id]", back_populates="from_user")
    ratings_received = relationship("Rating", foreign_keys="[Rating.to_user_id]", back_populates="to_user")
    complaints = relationship("Complaint", back_populates="from_user")


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    car_model = Column(String, nullable=False)
    car_number = Column(String, nullable=False)
    car_color = Column(String, nullable=False)
    license_photo = Column(String, nullable=True)  # Telegram file_id
    is_verified = Column(Boolean, default=False)
    is_online = Column(Boolean, default=False)
    current_lat = Column(Float, nullable=True)
    current_lon = Column(Float, nullable=True)
    avg_rating = Column(Float, default=5.0)
    total_trips = Column(Integer, default=0)

    # Relationships
    user = relationship("User", back_populates="driver_profile")
    orders = relationship("Order", back_populates="driver")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    passenger_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    from_address = Column(String, nullable=False)
    to_address = Column(String, nullable=False)
    from_lat = Column(Float, nullable=False)
    from_lon = Column(Float, nullable=False)
    to_lat = Column(Float, nullable=False)
    to_lon = Column(Float, nullable=False)
    status = Column(String, default="pending")  # pending, accepted, in_progress, completed, cancelled
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    passenger = relationship("User", back_populates="orders_as_passenger")
    driver = relationship("Driver", back_populates="orders")
    ratings = relationship("Rating", back_populates="order")
    complaints = relationship("Complaint", back_populates="order")


class Rating(Base):
    __tablename__ = "ratings"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    from_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    score = Column(Integer, nullable=False)
    comment = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    order = relationship("Order", back_populates="ratings")
    from_user = relationship("User", foreign_keys=[from_user_id], back_populates="ratings_given")
    to_user = relationship("User", foreign_keys=[to_user_id], back_populates="ratings_received")

    __table_args__ = (
        UniqueConstraint("order_id", "from_user_id", name="uq_order_rating_from_user"),
    )


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    from_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reason = Column(String, nullable=False)
    status = Column(String, default="open")  # open, resolved

    # Relationships
    order = relationship("Order", back_populates="complaints")
    from_user = relationship("User", back_populates="complaints")
