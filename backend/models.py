import os
from datetime import datetime, date, time
from typing import Optional, List

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Time,
    Float,
    Boolean,
    ForeignKey,
    DateTime,
    Text,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship, backref, validates

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    full_name = Column(String(120), nullable=True)
    phone_number = Column(String(20), nullable=True)
    profile_picture_url = Column(String(255), nullable=True)
    is_driver = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    rides_offered = relationship(
        "Ride",
        back_populates="driver",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Ride.driver_id",
    )
    ride_requests = relationship(
        "RideRequest",
        back_populates="passenger",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="RideRequest.passenger_id",
    )
    messages_sent = relationship(
        "Message",
        back_populates="sender",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Message.sender_id",
    )
    notifications = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Notification.user_id",
    )
    reviews_written = relationship(
        "Review",
        back_populates="author",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Review.author_id",
    )
    reviews_received = relationship(
        "Review",
        back_populates="recipient",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Review.recipient_id",
    )

    def __repr__(self):
        return f"<User id={self.id} username={self.username} email={self.email}>"

    @validates("email")
    def validate_email(self, key, address):
        if not address or "@" not in address:
            raise ValueError("Invalid email address")
        return address.lower()

    @validates("username")
    def validate_username(self, key, username):
        if not username or len(username) < 3:
            raise ValueError("Username must be at least 3 characters long")
        return username


class Ride(db.Model):
    __tablename__ = "rides"
    __table_args__ = (
        Index("idx_rides_origin_destination_date", "origin", "destination", "date"),
    )

    id = Column(Integer, primary_key=True)
    driver_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    origin = Column(String(100), nullable=False, index=True)
    destination = Column(String(100), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    time = Column(Time, nullable=False)
    available_seats = Column(Integer, nullable=False)
    price = Column(Float, nullable=True, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    driver = relationship("User", back_populates="rides_offered", foreign_keys=[driver_id])
    ride_requests = relationship(
        "RideRequest",
        back_populates="ride",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="RideRequest.ride_id",
    )
    messages = relationship(
        "Message",
        back_populates="ride",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Message.ride_id",
    )
    reviews = relationship(
        "Review",
        back_populates="ride",
        cascade="all, delete-orphan",
        lazy="dynamic",
        foreign_keys="Review.ride_id",
    )

    def __repr__(self):
        return (
            f"<Ride id={self.id} driver_id={self.driver_id} "
            f"{self.origin} -> {self.destination} on {self.date} at {self.time}>"
        )

    @validates("available_seats")
    def validate_available_seats(self, key, seats):
        if seats < 1:
            raise ValueError("Available seats must be at least 1")
        return seats

    @validates("price")
    def validate_price(self, key, price):
        if price is not None and price < 0:
            raise ValueError("Price cannot be negative")
        return price


class RideRequest(db.Model):
    __tablename__ = "ride_requests"
    __table_args__ = (
        UniqueConstraint("ride_id", "passenger_id", name="uq_ride_passenger"),
    )

    id = Column(Integer, primary_key=True)
    ride_id = Column(Integer, ForeignKey("rides.id"), nullable=False, index=True)
    passenger_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="pending")  # pending, accepted, rejected, cancelled
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    responded_at = Column(DateTime, nullable=True)

    ride = relationship("Ride", back_populates="ride_requests", foreign_keys=[ride_id])
    passenger = relationship("User", back_populates="ride_requests", foreign_keys=[passenger_id])

    def __repr__(self):
        return f"<RideRequest id={self.id} ride_id={self.ride_id} passenger_id={self.passenger_id} status={self.status}>"

    @validates("status")
    def validate_status(self, key, status):
        allowed = {"pending", "accepted", "rejected", "cancelled"}
        if status not in allowed:
            raise ValueError(f"Invalid status '{status}', must be one of {allowed}")
        return status


class Message(db.Model):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    ride_id = Column(Integer, ForeignKey("rides.id"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)

    ride = relationship("Ride", back_populates="messages", foreign_keys=[ride_id])
    sender = relationship("User", back_populates="messages_sent", foreign_keys=[sender_id])

    def __repr__(self):
        return f"<Message id={self.id} ride_id={self.ride_id} sender_id={self.sender_id} sent_at={self.sent_at}>"

    @validates("content")
    def validate_content(self, key, content):
        if not content or not content.strip():
            raise ValueError("Message content cannot be empty")
        return content.strip()


class Notification(db.Model):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    related_ride_id = Column(Integer, ForeignKey("rides.id"), nullable=True, index=True)

    user = relationship("User", back_populates="notifications", foreign_keys=[user_id])
    related_ride = relationship("Ride", foreign_keys=[related_ride_id])

    def __repr__(self):
        return f"<Notification id={self.id} user_id={self.user_id} title={self.title} is_read={self.is_read}>"

    @validates("title")
    def validate_title(self, key, title):
        if not title or not title.strip():
            raise ValueError("Notification title cannot be empty")
        return title.strip()

    @validates("message")
    def validate_message(self, key, message):
        if not message or not message.strip():
            raise ValueError("Notification message cannot be empty")
        return message.strip()


class Review(db.Model):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("author_id", "recipient_id", "ride_id", name="uq_review_author_recipient_ride"),
    )

    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    ride_id = Column(Integer, ForeignKey("rides.id"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)  # 1 to 5
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    author = relationship("User", back_populates="reviews_written", foreign_keys=[author_id])
    recipient = relationship("User", back_populates="reviews_received", foreign_keys=[recipient_id])
    ride = relationship("Ride", back_populates="reviews", foreign_keys=[ride_id])

    def __repr__(self):
        return (
            f"<Review id={self.id} author_id={self.author_id} recipient_id={self.recipient_id} "
            f"ride_id={self.ride_id} rating={self.rating}>"
        )

    @validates("rating")
    def validate_rating(self, key, rating):
        if not (1 <= rating <= 5):
            raise ValueError("Rating must be an integer between 1 and 5")
        return rating

    @validates("comment")
    def validate_comment(self, key, comment):
        if comment is not None and not comment.strip():
            return None
        return comment.strip() if comment else None