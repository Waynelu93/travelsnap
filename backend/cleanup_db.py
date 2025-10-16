#!/usr/bin/env python3
"""
Database cleanup script for the 补打卡 application.
This script provides options to clean up the database.
"""

import sys
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.config import get_settings
from app.models import Base, User, Upload, SavedPlace, GeneratedImage

def get_db_session():
    """Get database session"""
    settings = get_settings()
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()

def show_database_stats():
    """Show current database statistics"""
    db = get_db_session()
    try:
        print("📊 Current Database Statistics:")
        print("=" * 50)
        
        # Count records in each table
        users_count = db.query(User).count()
        uploads_count = db.query(Upload).count()
        places_count = db.query(SavedPlace).count()
        images_count = db.query(GeneratedImage).count()
        
        print(f"👥 Users: {users_count}")
        print(f"📸 Uploads: {uploads_count}")
        print(f"📍 Saved Places: {places_count}")
        print(f"🎨 Generated Images: {images_count}")
        
        # Show file sizes
        if os.path.exists('app.db'):
            db_size = os.path.getsize('app.db')
            print(f"💾 Database file size: {db_size / 1024:.1f} KB")
        
        # Show recent activity
        recent_users = db.query(User).order_by(User.created_at.desc()).limit(3).all()
        if recent_users:
            print("\n🕒 Recent Users:")
            for user in recent_users:
                print(f"  - {user.name or user.email} (created: {user.created_at.strftime('%Y-%m-%d %H:%M')})")
        
        print("=" * 50)
        
    finally:
        db.close()

def cleanup_orphaned_data():
    """Clean up orphaned data (uploads without users, etc.)"""
    db = get_db_session()
    try:
        print("🧹 Cleaning up orphaned data...")
        
        # Find orphaned uploads (uploads without valid users)
        orphaned_uploads = db.query(Upload).filter(
            ~Upload.user_id.in_(db.query(User.id))
        ).all()
        
        # Find orphaned saved places
        orphaned_places = db.query(SavedPlace).filter(
            ~SavedPlace.user_id.in_(db.query(User.id))
        ).all()
        
        # Find orphaned generated images
        orphaned_images = db.query(GeneratedImage).filter(
            ~GeneratedImage.user_id.in_(db.query(User.id))
        ).all()
        
        total_cleaned = 0
        
        if orphaned_uploads:
            print(f"  🗑️  Deleting {len(orphaned_uploads)} orphaned uploads...")
            for upload in orphaned_uploads:
                db.delete(upload)
            total_cleaned += len(orphaned_uploads)
        
        if orphaned_places:
            print(f"  🗑️  Deleting {len(orphaned_places)} orphaned saved places...")
            for place in orphaned_places:
                db.delete(place)
            total_cleaned += len(orphaned_places)
        
        if orphaned_images:
            print(f"  🗑️  Deleting {len(orphaned_images)} orphaned generated images...")
            for image in orphaned_images:
                db.delete(image)
            total_cleaned += len(orphaned_images)
        
        if total_cleaned > 0:
            db.commit()
            print(f"✅ Cleaned up {total_cleaned} orphaned records")
        else:
            print("✅ No orphaned data found")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Error during cleanup: {e}")
    finally:
        db.close()

def cleanup_old_data(days=30):
    """Clean up data older than specified days"""
    db = get_db_session()
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        print(f"🧹 Cleaning up data older than {days} days (before {cutoff_date.strftime('%Y-%m-%d')})...")
        
        # Clean up old uploads
        old_uploads = db.query(Upload).filter(Upload.created_at < cutoff_date).all()
        old_places = db.query(SavedPlace).filter(SavedPlace.created_at < cutoff_date).all()
        old_images = db.query(GeneratedImage).filter(GeneratedImage.created_at < cutoff_date).all()
        
        total_cleaned = 0
        
        if old_uploads:
            print(f"  🗑️  Deleting {len(old_uploads)} old uploads...")
            for upload in old_uploads:
                db.delete(upload)
            total_cleaned += len(old_uploads)
        
        if old_places:
            print(f"  🗑️  Deleting {len(old_places)} old saved places...")
            for place in old_places:
                db.delete(place)
            total_cleaned += len(old_places)
        
        if old_images:
            print(f"  🗑️  Deleting {len(old_images)} old generated images...")
            for image in old_images:
                db.delete(image)
            total_cleaned += len(old_images)
        
        if total_cleaned > 0:
            db.commit()
            print(f"✅ Cleaned up {total_cleaned} old records")
        else:
            print("✅ No old data found")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Error during cleanup: {e}")
    finally:
        db.close()

def reset_database():
    """Reset the entire database (WARNING: This will delete all data!)"""
    print("⚠️  WARNING: This will delete ALL data in the database!")
    print("This includes all users, uploads, saved places, and generated images.")
    
    confirm = input("Are you sure you want to reset the database? Type 'RESET' to confirm: ")
    if confirm != 'RESET':
        print("❌ Database reset cancelled")
        return
    
    db = get_db_session()
    try:
        print("🗑️  Resetting database...")
        
        # Drop all tables
        Base.metadata.drop_all(bind=db.bind)
        
        # Recreate all tables
        Base.metadata.create_all(bind=db.bind)
        
        print("✅ Database reset complete")
        
    except Exception as e:
        print(f"❌ Error during reset: {e}")
    finally:
        db.close()

def vacuum_database():
    """Vacuum the SQLite database to reclaim space"""
    if not os.path.exists('app.db'):
        print("❌ Database file not found")
        return
    
    db = get_db_session()
    try:
        print("🧹 Vacuuming database to reclaim space...")
        
        # Get size before vacuum
        size_before = os.path.getsize('app.db')
        
        # Execute VACUUM command
        db.execute(text("VACUUM"))
        db.commit()
        
        # Get size after vacuum
        size_after = os.path.getsize('app.db')
        space_reclaimed = size_before - size_after
        
        print(f"✅ Database vacuumed successfully")
        print(f"   Size before: {size_before / 1024:.1f} KB")
        print(f"   Size after: {size_after / 1024:.1f} KB")
        print(f"   Space reclaimed: {space_reclaimed / 1024:.1f} KB")
        
    except Exception as e:
        print(f"❌ Error during vacuum: {e}")
    finally:
        db.close()

def main():
    """Main function with interactive menu"""
    print("🧹 Database Cleanup Tool for 补打卡")
    print("=" * 50)
    
    while True:
        print("\nChoose an option:")
        print("1. Show database statistics")
        print("2. Clean up orphaned data")
        print("3. Clean up old data (30+ days)")
        print("4. Clean up old data (custom days)")
        print("5. Vacuum database (reclaim space)")
        print("6. Reset entire database (⚠️  DANGER)")
        print("0. Exit")
        
        choice = input("\nEnter your choice (0-6): ").strip()
        
        if choice == '0':
            print("👋 Goodbye!")
            break
        elif choice == '1':
            show_database_stats()
        elif choice == '2':
            cleanup_orphaned_data()
        elif choice == '3':
            cleanup_old_data(30)
        elif choice == '4':
            try:
                days = int(input("Enter number of days (data older than this will be deleted): "))
                cleanup_old_data(days)
            except ValueError:
                print("❌ Invalid number")
        elif choice == '5':
            vacuum_database()
        elif choice == '6':
            reset_database()
        else:
            print("❌ Invalid choice")
        
        input("\nPress Enter to continue...")

if __name__ == "__main__":
    main()
