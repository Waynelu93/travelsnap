#!/usr/bin/env python3
"""
Specific database cleanup operations
"""

import sys
import os
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.config import get_settings

def cleanup_operation(operation):
    """Perform specific cleanup operation"""
    settings = get_settings()
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
    )
    
    with engine.begin() as conn:  # Use begin() for transaction management
        if operation == "orphaned":
            print("🧹 Cleaning up orphaned data...")
            
            # Delete orphaned uploads
            result1 = conn.execute(text("""
                DELETE FROM uploads 
                WHERE user_id NOT IN (SELECT id FROM users)
            """))
            uploads_deleted = result1.rowcount
            
            # Delete orphaned saved places
            result2 = conn.execute(text("""
                DELETE FROM saved_places 
                WHERE user_id NOT IN (SELECT id FROM users)
            """))
            places_deleted = result2.rowcount
            
            # Delete orphaned generated images
            result3 = conn.execute(text("""
                DELETE FROM generated_images 
                WHERE user_id NOT IN (SELECT id FROM users)
            """))
            images_deleted = result3.rowcount
            
            total = uploads_deleted + places_deleted + images_deleted
            print(f"✅ Deleted {total} orphaned records:")
            print(f"   - {uploads_deleted} orphaned uploads")
            print(f"   - {places_deleted} orphaned saved places")
            print(f"   - {images_deleted} orphaned generated images")
            
        elif operation == "old_uploads":
            print("🧹 Cleaning up old uploads (30+ days)...")
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            result = conn.execute(text("""
                DELETE FROM uploads 
                WHERE created_at < :cutoff_date
            """), {"cutoff_date": cutoff_date})
            
            deleted = result.rowcount
            print(f"✅ Deleted {deleted} old uploads")
            
        elif operation == "old_places":
            print("🧹 Cleaning up old saved places (30+ days)...")
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            result = conn.execute(text("""
                DELETE FROM saved_places 
                WHERE created_at < :cutoff_date
            """), {"cutoff_date": cutoff_date})
            
            deleted = result.rowcount
            print(f"✅ Deleted {deleted} old saved places")
            
        elif operation == "old_images":
            print("🧹 Cleaning up old generated images (30+ days)...")
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            result = conn.execute(text("""
                DELETE FROM generated_images 
                WHERE created_at < :cutoff_date
            """), {"cutoff_date": cutoff_date})
            
            deleted = result.rowcount
            print(f"✅ Deleted {deleted} old generated images")
            
        elif operation == "all_places":
            print("🧹 Deleting all saved places...")
            
            result = conn.execute(text("DELETE FROM saved_places"))
            deleted = result.rowcount
            print(f"✅ Deleted {deleted} saved places")
            
        elif operation == "all_uploads":
            print("🧹 Deleting all uploads...")
            
            result = conn.execute(text("DELETE FROM uploads"))
            deleted = result.rowcount
            print(f"✅ Deleted {deleted} uploads")
            
        elif operation == "all_images":
            print("🧹 Deleting all generated images...")
            
            result = conn.execute(text("DELETE FROM generated_images"))
            deleted = result.rowcount
            print(f"✅ Deleted {deleted} generated images")
            
        elif operation == "vacuum":
            print("🧹 Vacuuming database...")
            
            # Get size before vacuum
            size_before = os.path.getsize('app.db') if os.path.exists('app.db') else 0
            
            # Execute VACUUM
            conn.execute(text("VACUUM"))
            
            # Get size after vacuum
            size_after = os.path.getsize('app.db') if os.path.exists('app.db') else 0
            space_reclaimed = size_before - size_after
            
            print(f"✅ Database vacuumed")
            print(f"   Space reclaimed: {space_reclaimed / 1024:.1f} KB")
            
        else:
            print(f"❌ Unknown operation: {operation}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python cleanup_specific.py <operation>")
        print("Available operations:")
        print("  orphaned     - Clean up orphaned data")
        print("  old_uploads  - Delete uploads older than 30 days")
        print("  old_places   - Delete saved places older than 30 days")
        print("  old_images   - Delete generated images older than 30 days")
        print("  all_places   - Delete all saved places")
        print("  all_uploads  - Delete all uploads")
        print("  all_images   - Delete all generated images")
        print("  vacuum       - Vacuum database to reclaim space")
        sys.exit(1)
    
    operation = sys.argv[1]
    cleanup_operation(operation)
