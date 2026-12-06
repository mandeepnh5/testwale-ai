#!/usr/bin/env python3
"""
Test script to verify the database storage functionality works correctly.
"""

from models import SessionLocal, UploadedFiles
from upload_ppt import save_file_to_db, load_file_from_db
from datetime import datetime
import uuid

def test_file_storage():
    """Test the file storage and retrieval functionality"""
    db = SessionLocal()
    
    try:
        # Test data
        test_user_id = str(uuid.uuid4())
        test_filename = "test_presentation.pptx"
        test_content_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        test_content = b"This is test PPT content"
        
        print(f"🧪 Testing with user_id: {test_user_id}")
        
        # Test saving
        print("📤 Testing file save...")
        success = save_file_to_db(db, test_user_id, test_filename, test_content_type, test_content)
        
        if success:
            print("✅ File saved successfully!")
        else:
            print("❌ File save failed!")
            return False
        
        # Test loading
        print("📥 Testing file load...")
        loaded_data = load_file_from_db(db, test_user_id)
        
        if loaded_data:
            print("✅ File loaded successfully!")
            print(f"  - Filename: {loaded_data['filename']}")
            print(f"  - Content Type: {loaded_data['content_type']}")
            print(f"  - Content Size: {loaded_data['file_size']} bytes")
            print(f"  - Upload Time: {loaded_data['upload_timestamp']}")
            
            # Verify content
            if loaded_data['content'] == test_content:
                print("✅ Content verification passed!")
            else:
                print("❌ Content verification failed!")
                return False
        else:
            print("❌ File load failed!")
            return False
        
        # Test cleanup
        print("🧹 Testing cleanup (deleting test file)...")
        db.query(UploadedFiles).filter(UploadedFiles.user_id == test_user_id).delete()
        db.commit()
        print("✅ Test file cleaned up!")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 Starting database storage test...")
    success = test_file_storage()
    
    if success:
        print("\n🎉 All tests passed! Database storage is working correctly.")
    else:
        print("\n💥 Tests failed! Please check the database configuration.")
