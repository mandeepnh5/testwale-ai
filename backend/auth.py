"""
Authentication and user management routes for Genstrive backend.

This module sets up endpoints for user registration, login, token retrieval, and role fetching.
It integrates Firebase authentication and PostgreSQL for user data storage.
"""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from firebase_admin import auth as firebase_auth, credentials, initialize_app, _apps
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer, TIMESTAMP, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from fastapi import APIRouter
from models import User  
import httpx
from starlette.concurrency import run_in_threadpool
import os
from dotenv import load_dotenv

# Firebase Initialization
if not _apps:
    cred = credentials.Certificate("firebase-adminsdk.json")
    initialize_app(cred)

load_dotenv()

# Database setup
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()



# Bearer token security scheme
security = HTTPBearer()


class RegisterUser(BaseModel):
    """
    Pydantic model for user registration payload.
    """
    EMAIL: str
    Phone_number: str
    User_name: str
    Password_hash: str
    Role: str

authRouter = APIRouter()

@authRouter.post("/register_user")
def register_user(user: RegisterUser):
    """
    Registers a new user in the database.

    Args:
        user (RegisterUser): User registration data.

    Returns:
        dict: Success message.
    """
    db = SessionLocal()
    try:
        print(user)
        now_time = datetime.now()
        created_at = now_time.strftime("%Y-%m-%d %H:%M:%S")
        last_login = created_at
        new_user = User(
            EMAIL=user.EMAIL,
            Phone_number=user.Phone_number,
            User_name=user.User_name,
            Password_hash=user.Password_hash,
            Role=user.Role,
            Last_Login_at=last_login,
            Enrolled_Since=created_at
        )
        db.add(new_user)
        db.commit()
        return {"message": "User registered successfully"}
    finally:
        db.close()


class LoginUser(BaseModel):
    """
    Pydantic model for user login payload.
    """
    EMAIL: str
    Phone_number: str
    Role: str

from fastapi import Request

async def get_firebase_uid(request: Request) -> str:
    """
    Extracts and verifies Firebase token from request headers.

    Args:
        request (Request): FastAPI request object.

    Returns:
        str: Firebase UID of the authenticated user.

    Raises:
        HTTPException: If the token is missing, invalid, or verification fails.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid token")

    token = auth_header.split(" ")[1]
    print(f"Token received: {token}")
    try:
        print("Verifying Firebase token...")

        # ✅ Run sync blocking call in background thread
        decoded_token = await run_in_threadpool(firebase_auth.verify_id_token, token)

        print(f"Decoded token: {decoded_token}")
        return decoded_token["uid"]
    except Exception as e:
        print(f"Firebase token verification failed: {e}")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Firebase token")


@authRouter.post("/login")
async def login(user: LoginUser, uid: str = Depends(get_firebase_uid)):
    print("🔥 User login attempt")
    db = SessionLocal()
    try:
        print(f"User trying to log in: {user}")
        print(f"Firebase UID: {uid}")

        existing_user = db.query(User).filter(
            User.EMAIL == user.EMAIL,
            User.Phone_number == user.Phone_number
        ).first()
        print(f"Existing user found: {existing_user}")

        if not existing_user:
            raise HTTPException(status_code=404, detail="User not found")

        if existing_user.Role != user.Role:
            raise HTTPException(status_code=403, detail="User role mismatch")

        existing_user.Last_Login_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.commit()

        return {
            "message": "User logged in successfully",
            "uid": uid,
            "email": existing_user.EMAIL,
            "role": existing_user.Role,
        }

    except Exception as e:
        print("🔥 INTERNAL ERROR:", str(e))
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        db.close()


FIREBASE_API_KEY = os.getenv("FIREBASE_WEB_API_KEY")
FIREBASE_AUTH_URL = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_API_KEY}"


class TokenRequest(BaseModel):
    """
    Pydantic model for token retrieval payload.
    """
    email: str
    password: str

@authRouter.get("/get_token")
async def get_token(data: TokenRequest):
    """
    Retrieves a Firebase ID token using email and password.

    Args:
        data (TokenRequest): Email and password.

    Returns:
        dict: Firebase ID token.

    Raises:
        HTTPException: If the credentials are invalid.
    """
    print(f"Requesting token for email: {data.email}")
    payload = {
        "email": data.email,
        "password": data.password,
        "returnSecureToken": True
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(FIREBASE_AUTH_URL, json=payload)

    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = response.json().get("idToken")
    return {"token": token}


@authRouter.post("/user_role")
async def get_user_role(uid: str = Depends(get_firebase_uid)):
    """
    Fetches the role of a user based on their UID.

    Args:
        uid (str): Firebase UID from dependency.

    Returns:
        dict: User role.

    Raises:
        HTTPException: If the user is not found.
    """
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.Password_hash == uid).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        print('--------------------------------------------------------------',user.Role)
        return {"role": user.Role}
    finally:
        db.close()