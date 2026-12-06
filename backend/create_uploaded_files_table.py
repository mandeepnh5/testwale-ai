#!/usr/bin/env python3
"""
Script to create the uploaded_files table in the database.
Run this once before deploying the updated backend.
"""

from models import Base, engine, UploadedFiles
from sqlalchemy import text

def create_uploaded_files_table():
    """Create the uploaded_files table if it doesn't exist"""
    try:
        # Create the table
        Base.metadata.create_all(bind=engine, tables=[UploadedFiles.__table__])
        print("✅ Successfully created uploaded_files table")
        
        # Verify the table was created
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'uploaded_files'
                ORDER BY ordinal_position;
            """))
            
            columns = result.fetchall()
            if columns:
                print("\n📋 Table structure:")
                for column in columns:
                    print(f"  - {column[0]}: {column[1]}")
            else:
                print("⚠️ Table might not have been created properly")
                
    except Exception as e:
        print(f"❌ Error creating table: {e}")

if __name__ == "__main__":
    create_uploaded_files_table()
