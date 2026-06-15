"""
Configuration Module
====================
Centralized configuration management for the Automated LinkedIn Job Outreach System.
Loads environment variables from a .env file and provides sane defaults for all settings.

Usage:
    from config import Config
    app.config.from_object(Config)
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file in the project root
load_dotenv()


class Config:
    """
    Application configuration class.

    All sensitive values (keys, passwords) should be set via environment
    variables or a .env file. Defaults are provided for development only.
    """

    # --- Flask Core ---
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

    # --- Database ---
    SQLALCHEMY_DATABASE_URI = 'sqlite:///linkedin_outreach.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- File System Paths ---
    UPLOAD_FOLDER = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads'
    )
    EXPORT_FOLDER = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'exports'
    )
    LOG_FOLDER = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'logs'
    )

    # --- Upload Constraints ---
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

    # --- Rate Limiting (seconds) ---
    # Random delays between actions to avoid detection / throttling
    SEARCH_DELAY_MIN = 3
    SEARCH_DELAY_MAX = 7
    EMAIL_DELAY_MIN = 5
    EMAIL_DELAY_MAX = 10

    # --- Session Caps ---
    MAX_EMAILS_PER_SESSION = 5
    MAX_SEARCH_RESULTS = 10
