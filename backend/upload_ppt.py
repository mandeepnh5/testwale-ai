from fastapi import FastAPI, APIRouter, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Optional
from uuid import uuid4
from ppt_chatbot import generate_gemini_response
from fastapi import Body
from pydantic import BaseModel
import os
import socket
from datetime import datetime
from sqlalchemy.orm import Session
from models import SessionLocal, UploadedFiles
from sqlalchemy.exc import IntegrityError


class ChatRequest(BaseModel):
    user_id: str
    message: str


# Get pod/instance identifier
INSTANCE_ID = os.environ.get('HOSTNAME', socket.gethostname())

app = FastAPI()
router = APIRouter()


def get_db():
    """
    Dependency to provide a SQLAlchemy database session.
    
    Returns:
        Session: SQLAlchemy database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def save_file_to_db(db: Session, user_id: str, filename: str, content_type: str, content: bytes) -> bool:
    """Save file to database"""
    try:
        # Check if user_id already exists and delete old file
        existing_file = db.query(UploadedFiles).filter(UploadedFiles.user_id == user_id).first()
        if existing_file:
            db.delete(existing_file)
            db.commit()
        
        # Create new file record
        db_file = UploadedFiles(
            user_id=user_id,
            filename=filename,
            content_type=content_type,
            file_content=content,
            upload_timestamp=datetime.now(),
            file_size=len(content)
        )
        
        db.add(db_file)
        db.commit()
        db.refresh(db_file)
        return True
    except Exception as e:
        print(f"❌ Error saving file to database: {e}")
        db.rollback()
        return False


def load_file_from_db(db: Session, user_id: str) -> Optional[Dict]:
    """Load file data from database"""
    try:
        db_file = db.query(UploadedFiles).filter(UploadedFiles.user_id == user_id).first()
        if not db_file:
            return None
        
        return {
            "content": db_file.file_content,
            "content_type": db_file.content_type,
            "filename": db_file.filename,
            "upload_timestamp": db_file.upload_timestamp,
            "file_size": db_file.file_size
        }
    except Exception as e:
        print(f"❌ Error loading file from database: {e}")
        return None


def cleanup_old_files(db: Session, hours_old: int = 24):
    """Clean up files older than specified hours (optional maintenance function)"""
    try:
        from datetime import datetime, timedelta
        cutoff_time = datetime.now() - timedelta(hours=hours_old)
        
        old_files = db.query(UploadedFiles).filter(
            UploadedFiles.upload_timestamp < cutoff_time
        ).all()
        
        for old_file in old_files:
            db.delete(old_file)
        
        db.commit()
        print(f"🧹 Cleaned up {len(old_files)} old files")
        return len(old_files)
    except Exception as e:
        print(f"❌ Error cleaning up old files: {e}")
        db.rollback()
        return 0

@router.post("/upload")
async def upload_ppt(
    user_id: Optional[str] = Form(None),
    ppt: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if ppt.content_type not in (
        "application/vnd.ms-powerpoint",  # .ppt
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",  # .pptx
        "application/pdf"  # .pdf
    ):
        raise HTTPException(400, "Only .ppt, .pptx, or .pdf files are allowed")

    if user_id is None:
        user_id = str(uuid4())
        print(f"🆔 Generated new user_id: {user_id}")
    else:
        print(f"🆔 Using provided user_id: {user_id}")

    content = await ppt.read()
    
    # Save to database
    success = save_file_to_db(db, user_id, ppt.filename, ppt.content_type, content)
    
    if not success:
        raise HTTPException(500, "Failed to save file to database")

    print(f"✅ Stored PPT/PDF for user {user_id}: {ppt.filename} ({len(content)} bytes)")
    print(f"� Saved to database on instance: {INSTANCE_ID}")

    return {"userId": user_id, "filename": ppt.filename}


@router.get("/debug/files")
async def debug_uploaded_files(db: Session = Depends(get_db)):
    """Debug endpoint to check uploaded files"""
    try:
        # Get all files from database
        all_files = db.query(UploadedFiles).all()
        
        files_info = {}
        for file_record in all_files:
            files_info[file_record.user_id] = {
                "filename": file_record.filename,
                "content_type": file_record.content_type,
                "file_size": file_record.file_size,
                "upload_timestamp": file_record.upload_timestamp.isoformat(),
            }
        
        return {
            "instance_id": INSTANCE_ID,
            "database_storage": {
                "total_files": len(all_files),
                "user_ids": [f.user_id for f in all_files],
                "files_info": files_info
            }
        }
    except Exception as e:
        return {
            "instance_id": INSTANCE_ID,
            "error": str(e),
            "database_storage": {
                "total_files": 0,
                "user_ids": [],
                "files_info": {}
            }
        }


@router.post("/admin/cleanup")
async def cleanup_old_uploaded_files(hours_old: int = 24, db: Session = Depends(get_db)):
    """Admin endpoint to clean up old uploaded files"""
    try:
        deleted_count = cleanup_old_files(db, hours_old)
        return {
            "message": f"Successfully cleaned up {deleted_count} files older than {hours_old} hours",
            "deleted_files": deleted_count,
            "instance_id": INSTANCE_ID
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")


@router.post("/chat")
async def chat_with_ppt(request: ChatRequest, db: Session = Depends(get_db)):
    user_id = request.user_id
    message = request.message
    
    print(f"🔍 Chat request for user_id: {user_id}")
    print(f"📝 Message: {message}")
    print(f"🏠 Instance ID: {INSTANCE_ID}")
    
    # Load file data from database
    file_data = load_file_from_db(db, user_id)

    if not file_data:
        print(f"❌ No file found for user {user_id} on instance {INSTANCE_ID}")
        # Get all available user IDs for debugging
        try:
            all_files = db.query(UploadedFiles).all()
            available_users = [f.user_id for f in all_files]
            print(f"Available users in database: {available_users}")
        except Exception as e:
            print(f"Error querying database: {e}")
        raise HTTPException(status_code=404, detail="No file found for this user.")

    content = file_data["content"]
    content_type = file_data["content_type"]
    
    print(f"✅ Found file for user {user_id} on instance {INSTANCE_ID}")
    print(f"📄 File: {file_data['filename']} ({file_data['file_size']} bytes)")
    print(f"🕒 Uploaded: {file_data['upload_timestamp']}")

    try:
        response = await generate_gemini_response(user_id, message, content, content_type)
        return {"response": response}
    except Exception as e:
        print(f"⚠️ Error while generating response: {e}")
        raise HTTPException(status_code=500, detail=str(e))
