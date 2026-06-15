"""
Database Models
===============
SQLAlchemy ORM models for the Automated LinkedIn Job Outreach System.

Models:
    - Job:            Scraped LinkedIn job/recruiter entries.
    - EmailLog:       Audit trail of every outreach email sent.
    - SearchHistory:  Log of keyword searches executed.
    - UserSettings:   Per-user configuration and resume path.
"""

import logging
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy  # type: ignore[import]

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shared SQLAlchemy instance – imported by the app factory & other modules.
# ---------------------------------------------------------------------------
db = SQLAlchemy()


# ===========================================================================
#  Job Model
# ===========================================================================
class Job(db.Model):
    """Represents a single scraped LinkedIn job / recruiter posting."""

    __tablename__ = 'jobs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    recruiter_name = db.Column(db.String(100), nullable=True)
    company_name = db.Column(db.String(200), nullable=True)
    role_name = db.Column(db.String(200), nullable=True)
    recruiter_url = db.Column(db.String(500), nullable=True)
    post_url = db.Column(db.String(500), nullable=True)
    email = db.Column(db.String(200), nullable=True)
    source_keyword = db.Column(db.String(200), nullable=True)
    scraped_at = db.Column(db.DateTime, default=datetime.utcnow)
    bookmarked = db.Column(db.Boolean, default=False)
    email_sent = db.Column(db.Boolean, default=False)

    # Relationship – one job can have many email log entries
    email_logs = db.relationship(
        'EmailLog', backref='job', lazy=True, cascade='all, delete-orphan'
    )

    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialise the model instance to a JSON-friendly dictionary."""
        return {
            'id': self.id,
            'recruiter_name': self.recruiter_name,
            'company_name': self.company_name,
            'role_name': self.role_name,
            'recruiter_url': self.recruiter_url,
            'post_url': self.post_url,
            'email': self.email,
            'source_keyword': self.source_keyword,
            'scraped_at': (
                self.scraped_at.isoformat() if self.scraped_at else None
            ),
            'bookmarked': self.bookmarked,
            'email_sent': self.email_sent,
        }

    def __repr__(self) -> str:
        return (
            f"<Job id={self.id} recruiter='{self.recruiter_name}' "
            f"company='{self.company_name}' role='{self.role_name}'>"
        )


# ===========================================================================
#  EmailLog Model
# ===========================================================================
class EmailLog(db.Model):
    """Audit record of a single outreach email."""

    __tablename__ = 'email_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    job_id = db.Column(
        db.Integer, db.ForeignKey('jobs.id'), nullable=False
    )
    recipient_email = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(500), nullable=True)
    body = db.Column(db.Text, nullable=True)
    resume_path = db.Column(db.String(500), nullable=True)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='sent')

    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialise the model instance to a JSON-friendly dictionary."""
        return {
            'id': self.id,
            'job_id': self.job_id,
            'recipient_email': self.recipient_email,
            'subject': self.subject,
            'body': self.body,
            'resume_path': self.resume_path,
            'sent_at': (
                self.sent_at.isoformat() if self.sent_at else None
            ),
            'status': self.status,
        }

    def __repr__(self) -> str:
        return (
            f"<EmailLog id={self.id} job_id={self.job_id} "
            f"to='{self.recipient_email}' status='{self.status}'>"
        )


# ===========================================================================
#  SearchHistory Model
# ===========================================================================
class SearchHistory(db.Model):
    """Log entry for every keyword search the user performs."""

    __tablename__ = 'search_history'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    keyword = db.Column(db.String(200), nullable=False)
    results_count = db.Column(db.Integer, default=0)
    searched_at = db.Column(db.DateTime, default=datetime.utcnow)

    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialise the model instance to a JSON-friendly dictionary."""
        return {
            'id': self.id,
            'keyword': self.keyword,
            'results_count': self.results_count,
            'searched_at': (
                self.searched_at.isoformat() if self.searched_at else None
            ),
        }

    def __repr__(self) -> str:
        return (
            f"<SearchHistory id={self.id} keyword='{self.keyword}' "
            f"results={self.results_count}>"
        )


# ===========================================================================
#  UserSettings Model
# ===========================================================================
class UserSettings(db.Model):
    """Persisted per-user settings (credentials are kept in session only)."""

    __tablename__ = 'user_settings'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    linkedin_email = db.Column(db.String(200), nullable=True)
    gmail_email = db.Column(db.String(200), nullable=True)
    user_name = db.Column(db.String(200), default='Ritik Raj')
    resume_path = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Serialise the model instance to a JSON-friendly dictionary."""
        return {
            'id': self.id,
            'linkedin_email': self.linkedin_email,
            'gmail_email': self.gmail_email,
            'user_name': self.user_name,
            'resume_path': self.resume_path,
            'created_at': (
                self.created_at.isoformat() if self.created_at else None
            ),
        }

    def __repr__(self) -> str:
        return (
            f"<UserSettings id={self.id} name='{self.user_name}' "
            f"gmail='{self.gmail_email}'>"
        )


# ===========================================================================
#  Database Initialisation Helper
# ===========================================================================
def init_db(app):
    """
    Bind the shared SQLAlchemy instance to *app* and create all tables.

    This should be called once during app startup (typically inside the
    application factory).

    Args:
        app: The Flask application instance.
    """
    db.init_app(app)
    with app.app_context():
        db.create_all()
        logger.info("Database tables created / verified successfully.")
