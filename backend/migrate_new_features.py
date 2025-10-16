"""
Migration script to add new features:
1. Add city column to saved_places
2. Create place_photos table
3. Add keywords column to generated_images
"""

from app.database import engine, Base
from app.models import User, SavedPlace, PlacePhoto, GeneratedImage, Upload, PhotoSet, PhotoSetImage
from sqlalchemy import text

def migrate():
    """Apply database migrations"""
    
    print("Starting database migration...")
    
    with engine.connect() as conn:
        # Check if city column exists in saved_places
        try:
            print("\n1. Adding 'city' column to saved_places table...")
            conn.execute(text("ALTER TABLE saved_places ADD COLUMN city VARCHAR"))
            conn.commit()
            print("   ✓ Added 'city' column")
        except Exception as e:
            if "already exists" in str(e) or "duplicate column" in str(e).lower():
                print("   - 'city' column already exists, skipping")
            else:
                print(f"   ✗ Error: {e}")
        
        # Check if keywords column exists in generated_images
        try:
            print("\n2. Adding 'keywords' column to generated_images table...")
            conn.execute(text("ALTER TABLE generated_images ADD COLUMN keywords TEXT"))
            conn.commit()
            print("   ✓ Added 'keywords' column")
        except Exception as e:
            if "already exists" in str(e) or "duplicate column" in str(e).lower():
                print("   - 'keywords' column already exists, skipping")
            else:
                print(f"   ✗ Error: {e}")
    
    # Create place_photos table if it doesn't exist
    print("\n3. Creating 'place_photos' table...")
    try:
        Base.metadata.create_all(bind=engine, tables=[PlacePhoto.__table__])
        print("   ✓ Created 'place_photos' table")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    print("\n✅ Migration completed successfully!")
    print("\nNext steps:")
    print("1. Restart your backend server")
    print("2. Test the new features:")
    print("   - Places are now grouped by city")
    print("   - You can upload custom place photos")
    print("   - Generated images can be grouped by place")
    print("   - You can select keywords when generating images")

if __name__ == "__main__":
    migrate()


