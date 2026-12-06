"""
Database connection utilities for Genstrive backend.

This module provides a function to test the connectivity to the PostgreSQL database,
using credentials from environment variables or default values.
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
def test_db_connection():
    """
    Tests the connection to the PostgreSQL database using the configured credentials.

    Returns:
        bool: True if the connection is successful, False otherwise.
    """
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        conn.close()
        return True
    except psycopg2.Error:
        return False