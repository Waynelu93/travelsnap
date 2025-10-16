#!/usr/bin/env python3
"""
Comprehensive cleanup script for database and cache.
Cleans up database records, uploaded files, and cache entries.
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


def show_current_stats():
    """Show current database and cache statistics"""
    print("\n📊 Current Statistics")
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
        
        # Database file size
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
        print(f"  🔄 Total Requests: {cache_stats['total_requests']}")
    except Exception as e:
        print(f"\n🚀 Cache: Unable to get stats ({e})")
    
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
        # Get stats before clearing
        stats_before = cache.get_stats()
        entries_before = stats_before['entries']
        
        # Clear cache
        cache.clear()
        
        print(f"  ✅ Cleared {entries_before} cache entries")
        print(f"  ✅ Cache statistics reset")
        return True
    except Exception as e:
        print(f"  ❌ Error clearing cache: {e}")
        return False


def cleanup_database(keep_users=False):
    """Clean up database records"""
    print("\n🗑️  Cleaning up database...")
    db = get_db_session()
    
    try:
        deleted_counts = {}
        
        # Delete generated images
        count = db.query(GeneratedImage).delete()
        deleted_counts['Generated Images'] = count
        print(f"  ✅ Deleted {count} generated images")
        
        # Delete photo set images
        count = db.query(PhotoSetImage).delete()
        deleted_counts['Photo Set Images'] = count
        print(f"  ✅ Deleted {count} photo set images")
        
        # Delete photo sets
        count = db.query(PhotoSet).delete()
        deleted_counts['Photo Sets'] = count
        print(f"  ✅ Deleted {count} photo sets")
        
        # Delete place photos
        count = db.query(PlacePhoto).delete()
        deleted_counts['Place Photos'] = count
        print(f"  ✅ Deleted {count} place photos")
        
        # Delete uploads
        count = db.query(Upload).delete()
        deleted_counts['Uploads'] = count
        print(f"  ✅ Deleted {count} uploads")
        
        # Delete saved places
        count = db.query(SavedPlace).delete()
        deleted_counts['Saved Places'] = count
        print(f"  ✅ Deleted {count} saved places")
        
        # Delete users (optional)
        if not keep_users:
            count = db.query(User).delete()
            deleted_counts['Users'] = count
            print(f"  ✅ Deleted {count} users")
        else:
            print(f"  ⏭️  Kept users (as requested)")
        
        db.commit()
        print("  ✅ Database cleanup complete")
        return deleted_counts
        
    except Exception as e:
        db.rollback()
        print(f"  ❌ Error cleaning database: {e}")
        return None
    finally:
        db.close()


def cleanup_files():
    """Clean up uploaded files"""
    print("\n📁 Cleaning up uploaded files...")
    
    uploads_dir = Path('uploads')
    if not uploads_dir.exists():
        print("  ℹ️  No uploads directory found")
        return
    
    try:
        # Count files before deletion
        file_count = sum(1 for f in uploads_dir.rglob('*') if f.is_file())
        
        # Delete all files in uploads directory
        for item in uploads_dir.iterdir():
            if item.is_file():
                item.unlink()
                print(f"  🗑️  Deleted file: {item.name}")
            elif item.is_dir():
                shutil.rmtree(item)
                print(f"  🗑️  Deleted directory: {item.name}/")
        
        print(f"  ✅ Deleted {file_count} files")
        
    except Exception as e:
        print(f"  ❌ Error cleaning files: {e}")


def main():
    print("🧹 Comprehensive Cleanup Tool")
    print("=" * 60)
    print("This script will help you clean up:")
    print("  1. 🚀 Cache entries")
    print("  2. 🗄️  Database records")
    print("  3. 📁 Uploaded files")
    print("=" * 60)
    
    # Show current stats
    show_current_stats()
    
    print("\n⚠️  WARNING: This operation cannot be undone!")
    print("=" * 60)
    
    # Ask for confirmation
    print("\nWhat would you like to clean?")
    print("  1. Everything (cache + database + files)")
    print("  2. Cache only")
    print("  3. Database only (keep users)")
    print("  4. Database only (delete everything)")
    print("  5. Files only")
    print("  6. Cache + Database (keep files)")
    print("  0. Cancel")
    
    choice = input("\nEnter your choice (0-6): ").strip()
    
    if choice == "0":
        print("\n❌ Operation cancelled")
        return
    
    # Confirm
    print("\n⚠️  Are you absolutely sure?")
    confirm = input("Type 'yes' to continue: ").strip().lower()
    
    if confirm != "yes":
        print("\n❌ Operation cancelled")
        return
    
    print("\n🚀 Starting cleanup...")
    print("=" * 60)
    
    # Perform cleanup based on choice
    if choice == "1":
        # Everything
        clear_cache()
        cleanup_database(keep_users=False)
        cleanup_files()
    elif choice == "2":
        # Cache only
        clear_cache()
    elif choice == "3":
        # Database only (keep users)
        cleanup_database(keep_users=True)
    elif choice == "4":
        # Database only (delete everything)
        cleanup_database(keep_users=False)
    elif choice == "5":
        # Files only
        cleanup_files()
    elif choice == "6":
        # Cache + Database
        clear_cache()
        cleanup_database(keep_users=False)
    else:
        print("\n❌ Invalid choice")
        return
    
    # Show final stats
    print("\n" + "=" * 60)
    print("✅ Cleanup complete!")
    show_current_stats()


if __name__ == "__main__":
    main()


