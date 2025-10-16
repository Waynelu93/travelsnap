#!/usr/bin/env python3
"""
Automatic cleanup script - cleans database and cache without prompts.
Use this for automated cleanup.
"""

import sys
import os
import shutil
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pathlib import Path

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(__file__))

from app.config import get_settings
from app.models import Base, User, Upload, SavedPlace, GeneratedImage, PhotoSet, PhotoSetImage, PlacePhoto
from app.services.cache_service import get_cache


def get_db_session():
    """Get database session"""
    settings = get_settings()
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def show_stats(label="Statistics"):
    """Show current database and cache statistics"""
    print(f"\n📊 {label}")
    print("=" * 60)
    
    # Database stats
    db = get_db_session()
    try:
        users_count = db.query(User).count()
        uploads_count = db.query(Upload).count()
        places_count = db.query(SavedPlace).count()
        images_count = db.query(GeneratedImage).count()
        photo_sets_count = db.query(PhotoSet).count()
        place_photos_count = db.query(PlacePhoto).count()
        
        print("\n🗄️  Database:")
        print(f"  👥 Users: {users_count}")
        print(f"  📸 Uploads: {uploads_count}")
        print(f"  📍 Saved Places: {places_count}")
        print(f"  🎨 Generated Images: {images_count}")
        print(f"  📚 Photo Sets: {photo_sets_count}")
        print(f"  🖼️  Place Photos: {place_photos_count}")
        
        if os.path.exists('app.db'):
            db_size = os.path.getsize('app.db')
            print(f"  💾 Database size: {db_size / 1024 / 1024:.2f} MB")
    finally:
        db.close()
    
    # Cache stats
    try:
        cache = get_cache()
        cache_stats = cache.get_stats()
        print("\n🚀 Cache:")
        print(f"  📦 Entries: {cache_stats['entries']}")
        print(f"  ✅ Hits: {cache_stats['hits']}")
        print(f"  ❌ Misses: {cache_stats['misses']}")
        print(f"  📊 Hit Rate: {cache_stats['hit_rate']}%")
    except Exception as e:
        print(f"\n🚀 Cache: Unable to get stats")
    
    # Upload directory size
    uploads_dir = Path('uploads')
    if uploads_dir.exists():
        total_size = sum(f.stat().st_size for f in uploads_dir.rglob('*') if f.is_file())
        file_count = sum(1 for f in uploads_dir.rglob('*') if f.is_file())
        print(f"\n📁 Upload Directory:")
        print(f"  📄 Files: {file_count}")
        print(f"  💾 Total size: {total_size / 1024 / 1024:.2f} MB")
    
    print("=" * 60)


def clear_cache():
    """Clear all cache entries"""
    print("\n🧹 Clearing cache...")
    try:
        cache = get_cache()
        stats_before = cache.get_stats()
        entries_before = stats_before['entries']
        
        cache.clear()
        
        print(f"  ✅ Cleared {entries_before} cache entries")
        return True
    except Exception as e:
        print(f"  ❌ Error clearing cache: {e}")
        return False


def cleanup_database():
    """Clean up all database records"""
    print("\n🗑️  Cleaning up database...")
    db = get_db_session()
    
    try:
        # Delete in correct order (respecting foreign keys)
        count = db.query(GeneratedImage).delete()
        print(f"  ✅ Deleted {count} generated images")
        
        count = db.query(PhotoSetImage).delete()
        print(f"  ✅ Deleted {count} photo set images")
        
        count = db.query(PhotoSet).delete()
        print(f"  ✅ Deleted {count} photo sets")
        
        count = db.query(PlacePhoto).delete()
        print(f"  ✅ Deleted {count} place photos")
        
        count = db.query(Upload).delete()
        print(f"  ✅ Deleted {count} uploads")
        
        count = db.query(SavedPlace).delete()
        print(f"  ✅ Deleted {count} saved places")
        
        count = db.query(User).delete()
        print(f"  ✅ Deleted {count} users")
        
        db.commit()
        print("  ✅ Database cleanup complete")
        return True
        
    except Exception as e:
        db.rollback()
        print(f"  ❌ Error cleaning database: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def cleanup_files():
    """Clean up uploaded files"""
    print("\n📁 Cleaning up uploaded files...")
    
    uploads_dir = Path('uploads')
    if not uploads_dir.exists():
        print("  ℹ️  No uploads directory found")
        return True
    
    try:
        file_count = sum(1 for f in uploads_dir.rglob('*') if f.is_file())
        
        for item in uploads_dir.iterdir():
            if item.is_file():
                item.unlink()
            elif item.is_dir():
                shutil.rmtree(item)
        
        print(f"  ✅ Deleted {file_count} files and all subdirectories")
        return True
        
    except Exception as e:
        print(f"  ❌ Error cleaning files: {e}")
        return False


def main():
    print("🧹 Automatic Cleanup Tool")
    print("=" * 60)
    print("This will clean up EVERYTHING:")
    print("  • 🚀 All cache entries")
    print("  • 🗄️  All database records")
    print("  • 📁 All uploaded files")
    print("=" * 60)
    
    # Show before stats
    show_stats("Before Cleanup")
    
    print("\n🚀 Starting automatic cleanup...")
    print("=" * 60)
    
    # Perform cleanup
    cache_ok = clear_cache()
    db_ok = cleanup_database()
    files_ok = cleanup_files()
    
    # Show after stats
    print("\n" + "=" * 60)
    if cache_ok and db_ok and files_ok:
        print("✅ Cleanup completed successfully!")
    else:
        print("⚠️  Cleanup completed with some errors")
    
    show_stats("After Cleanup")


if __name__ == "__main__":
    main()


