#!/usr/bin/env python3
"""
Simple script to show database statistics
"""

import sys
import os
from sqlalchemy import create_engine, text

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.config import get_settings
from app.models import Base, User, Upload, SavedPlace, GeneratedImage

def show_database_stats():
    """Show current database statistics"""
    settings = get_settings()
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
    )
    
    with engine.connect() as conn:
        print("📊 Current Database Statistics:")
        print("=" * 50)
        
        # Count records in each table
        users_count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
        uploads_count = conn.execute(text("SELECT COUNT(*) FROM uploads")).scalar()
        places_count = conn.execute(text("SELECT COUNT(*) FROM saved_places")).scalar()
        images_count = conn.execute(text("SELECT COUNT(*) FROM generated_images")).scalar()
        
        print(f"👥 Users: {users_count}")
        print(f"📸 Uploads: {uploads_count}")
        print(f"📍 Saved Places: {places_count}")
        print(f"🎨 Generated Images: {images_count}")
        
        # Show file sizes
        if os.path.exists('app.db'):
            db_size = os.path.getsize('app.db')
            print(f"💾 Database file size: {db_size / 1024:.1f} KB")
        
        # Show recent users
        recent_users = conn.execute(text("""
            SELECT name, email, created_at 
            FROM users 
            ORDER BY created_at DESC 
            LIMIT 3
        """)).fetchall()
        
        if recent_users:
            print("\n🕒 Recent Users:")
            for user in recent_users:
                name = user[0] or user[1]  # Use name if available, otherwise email
                created_at = user[2]
                print(f"  - {name} (created: {created_at})")
        
        print("=" * 50)

if __name__ == "__main__":
    show_database_stats()
