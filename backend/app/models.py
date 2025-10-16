from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    google_id = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    picture = Column(String, nullable=True)
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    uploads = relationship("Upload", back_populates="user", cascade="all, delete-orphan")
    generated_images = relationship("GeneratedImage", back_populates="user", cascade="all, delete-orphan")
    saved_places = relationship("SavedPlace", back_populates="user", cascade="all, delete-orphan")
    photo_sets = relationship("PhotoSet", back_populates="user", cascade="all, delete-orphan")
    place_photos = relationship("PlacePhoto", back_populates="user", cascade="all, delete-orphan")


class Upload(Base):
    """Uploaded user photo model"""
    __tablename__ = "uploads"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="uploads")
    generated_images = relationship("GeneratedImage", back_populates="source_photo")
    photo_set_images = relationship("PhotoSetImage", back_populates="upload")


class SavedPlace(Base):
    """User's saved place from Google Maps"""
    __tablename__ = "saved_places"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    place_id = Column(String, nullable=False)  # Google Place ID
    name = Column(String, nullable=False)
    address = Column(String, nullable=True)
    city = Column(String, nullable=True)  # Extracted city/locality
    latitude = Column(String, nullable=True)
    longitude = Column(String, nullable=True)
    photo_reference = Column(String, nullable=True)
    types = Column(Text, nullable=True)  # JSON string of place types
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="saved_places")
    generated_images = relationship("GeneratedImage", back_populates="place")
    place_photos = relationship("PlacePhoto", back_populates="place", cascade="all, delete-orphan")


class PhotoSet(Base):
    """User's photo set (album) model"""
    __tablename__ = "photo_sets"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="photo_sets")
    photo_set_images = relationship("PhotoSetImage", back_populates="photo_set", cascade="all, delete-orphan")
    generated_images = relationship("GeneratedImage", back_populates="photo_set")


class PhotoSetImage(Base):
    """Association table for PhotoSet and Upload (many-to-many)"""
    __tablename__ = "photo_set_images"
    
    id = Column(Integer, primary_key=True, index=True)
    photo_set_id = Column(Integer, ForeignKey("photo_sets.id"), nullable=False)
    upload_id = Column(Integer, ForeignKey("uploads.id"), nullable=False)
    order = Column(Integer, nullable=False, default=0)  # For ordering photos in the set
    
    # Relationships
    photo_set = relationship("PhotoSet", back_populates="photo_set_images")
    upload = relationship("Upload", back_populates="photo_set_images")


class PlacePhoto(Base):
    """Custom uploaded photos for places"""
    __tablename__ = "place_photos"
    
    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(Integer, ForeignKey("saved_places.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    place = relationship("SavedPlace", back_populates="place_photos")
    user = relationship("User", back_populates="place_photos")


class GeneratedImage(Base):
    """AI generated image model"""
    __tablename__ = "generated_images"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    source_photo_id = Column(Integer, ForeignKey("uploads.id"), nullable=True)  # Made nullable for photo sets
    photo_set_id = Column(Integer, ForeignKey("photo_sets.id"), nullable=True)  # New field
    place_id = Column(Integer, ForeignKey("saved_places.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    keywords = Column(Text, nullable=True)  # JSON string: weather/mood/outfit keywords
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="generated_images")
    source_photo = relationship("Upload", back_populates="generated_images")
    photo_set = relationship("PhotoSet", back_populates="generated_images")
    place = relationship("SavedPlace", back_populates="generated_images")

