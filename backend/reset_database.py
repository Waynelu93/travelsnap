#!/usr/bin/env python3
"""
Reset database with new schema for photo sets feature.
This will delete all existing data and create fresh tables.
"""

import os
import sys

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(__file__))

from app.database import init_db
from app.config import get_settings

def main():
    settings = get_settings()
    db_path = "app.db"
    
    print("🗄️  Database Reset Tool")
    print("=" * 50)
    print("⚠️  WARNING: This will delete ALL data in the database!")
    print("=" * 50)
    
    if os.path.exists(db_path):
        print(f"\n📁 Found existing database: {db_path}")
        response = input("Are you sure you want to delete it? (yes/no): ").strip().lower()
        
        if response != "yes":
            print("❌ Operation cancelled.")
            return
        
        os.remove(db_path)
        print("✅ Old database deleted.")
    else:
        print(f"\n📁 No existing database found at {db_path}")
    
    print("\n🔨 Creating new database with updated schema...")
    init_db()
    print("✅ New database created successfully!")
    print("\n📋 New tables include:")
    print("  - users")
    print("  - uploads")
    print("  - saved_places")
    print("  - photo_sets (NEW)")
    print("  - photo_set_images (NEW)")
    print("  - generated_images (with photo_set_id column)")
    print("\n🎉 Database is ready to use!")

if __name__ == "__main__":
    main()

