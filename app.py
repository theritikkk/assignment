"""
Automated LinkedIn Job Outreach System
======================================
Main Flask application entry point.

This is an educational / demo project.
Do NOT use for spam or illegal scraping.

Modules used
------------
- Flask            – web framework
- Flask-SQLAlchemy – ORM
- pandas           – CSV / Excel export
- Werkzeug         – secure file handling

Author : Ritik Raj
Created: 2026-06-15
"""

# ---------------------------------------------------------------------------
#  Standard library
# ---------------------------------------------------------------------------
import os
import logging
from datetime import datetime
from functools import wraps

# ---------------------------------------------------------------------------
#  Third-party
# ---------------------------------------------------------------------------
import pandas as pd
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
    send_file,
    send_from_directory,
)
from werkzeug.utils import secure_filename

# ---------------------------------------------------------------------------
#  Local application
# ---------------------------------------------------------------------------
from config import Config
from database.models import db, init_db, Job, EmailLog, SearchHistory, UserSettings
from scraper.linkedin_scraper import LinkedInScraper
from mailer.gmail_sender import GmailSender

# ---------------------------------------------------------------------------
#  Module-level logger (configured later by setup_logging)
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)


# ===================================================================
#  Helper Functions
# ===================================================================

def allowed_file(filename: str) -> bool:
    """
    Check whether *filename* has an allowed extension.

    Returns:
        True if the file extension is in Config.ALLOWED_EXTENSIONS.
    """
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def login_required(f):
    """
    Decorator that protects a route so that only logged-in users can
    access it.  If the user is not authenticated (no ``logged_in`` flag
    in the session) they are redirected to the login page.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def setup_logging(app: Flask) -> None:
    """
    Configure application logging with both file and console handlers.

    - File handler   : writes to ``<LOG_FOLDER>/app.log``
    - Console handler: writes to stderr

    Both handlers use the same formatter for consistency.
    """
    log_folder = app.config.get('LOG_FOLDER', 'logs')
    os.makedirs(log_folder, exist_ok=True)

    log_file = os.path.join(log_folder, 'app.log')

    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s (%(funcName)s): %(message)s'
    )

    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Attach to the root logger so all modules benefit
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    logger.info("Logging initialised – file: %s", log_file)


def ensure_directories(app: Flask) -> None:
    """
    Create required directories (uploads, exports, logs) if they do not
    already exist.
    """
    dirs = [
        app.config.get('UPLOAD_FOLDER', 'static/uploads'),
        app.config.get('EXPORT_FOLDER', 'exports'),
        app.config.get('LOG_FOLDER', 'logs'),
    ]
    for directory in dirs:
        os.makedirs(directory, exist_ok=True)
        logger.debug("Ensured directory exists: %s", directory)


# ===================================================================
#  Application Factory
# ===================================================================

def create_app() -> Flask:
    """
    Flask application factory.

    1. Create the Flask app instance.
    2. Load configuration from :class:`config.Config`.
    3. Initialise the database.
    4. Set up logging.
    5. Ensure required directories exist.
    6. Register all routes & error handlers.
    7. Return the app.
    """
    app = Flask(__name__)
    app.config.from_object(Config)

    # --- Database ---
    init_db(app)

    # --- Logging ---
    setup_logging(app)

    # --- Directories ---
    ensure_directories(app)

    # ------------------------------------------------------------------
    #  Register routes inside the factory so they close over ``app``.
    # ------------------------------------------------------------------
    _register_routes(app)
    _register_error_handlers(app)

    logger.info("Application created successfully.")
    return app


# ===================================================================
#  Route Registration
# ===================================================================

def _register_routes(app: Flask) -> None:  # noqa: C901 (complexity OK for route file)
    """Bind all URL rules to *app*."""

    # ---------------------------------------------------------------
    #  1. LOGIN  (GET / POST  /)
    # ---------------------------------------------------------------
    @app.route('/', methods=['GET', 'POST'])
    def login():
        """
        **GET** : Render the login form.
        **POST**: Validate credentials, store them in the session,
                  persist basic user settings in the DB, and redirect
                  to the dashboard.
        """
        if request.method == 'GET':
            return render_template('login.html')

        # --- POST ---
        try:
            linkedin_email = request.form.get('linkedin_email', '').strip()
            linkedin_password = request.form.get('linkedin_password', '').strip()
            gmail_email = request.form.get('gmail_email', '').strip()
            gmail_app_password = request.form.get('gmail_app_password', '').strip()
            user_name = request.form.get('user_name', 'Ritik Raj').strip()

            # Basic validation
            if not linkedin_email or not linkedin_password:
                flash('LinkedIn credentials are required.', 'danger')
                return redirect(url_for('login'))

            if not gmail_email or not gmail_app_password:
                flash('Gmail credentials are required.', 'danger')
                return redirect(url_for('login'))

            # Persist in session (passwords stay in session only – never in DB)
            session['linkedin_email'] = linkedin_email
            session['linkedin_password'] = linkedin_password
            session['gmail_email'] = gmail_email
            session['gmail_app_password'] = gmail_app_password
            session['user_name'] = user_name
            session['logged_in'] = True

            # Upsert UserSettings row (keyed by linkedin_email)
            settings = UserSettings.query.filter_by(
                linkedin_email=linkedin_email
            ).first()

            if settings:
                settings.gmail_email = gmail_email
                settings.user_name = user_name
            else:
                settings = UserSettings(
                    linkedin_email=linkedin_email,
                    gmail_email=gmail_email,
                    user_name=user_name,
                )
                db.session.add(settings)

            db.session.commit()
            logger.info("User '%s' logged in.", user_name)
            flash(f'Welcome, {user_name}! You are now logged in.', 'success')
            return redirect(url_for('dashboard'))

        except Exception as exc:
            logger.exception("Login error: %s", exc)
            db.session.rollback()
            flash('An error occurred during login. Please try again.', 'danger')
            return redirect(url_for('login'))

    # ---------------------------------------------------------------
    #  2. DASHBOARD  (GET /dashboard)
    # ---------------------------------------------------------------
    @app.route('/dashboard')
    @login_required
    def dashboard():
        """Display key metrics and recent activity."""
        try:
            total_jobs = Job.query.count()
            total_emails = EmailLog.query.count()
            total_bookmarked = Job.query.filter_by(bookmarked=True).count()
            total_pending = Job.query.filter_by(email_sent=False).count()

            recent_jobs = (
                Job.query.order_by(Job.scraped_at.desc()).limit(10).all()
            )
            recent_emails = (
                EmailLog.query.order_by(EmailLog.sent_at.desc()).limit(10).all()
            )
            search_history = (
                SearchHistory.query
                .order_by(SearchHistory.searched_at.desc())
                .limit(10)
                .all()
            )

            return render_template(
                'dashboard.html',
                total_jobs=total_jobs,
                total_emails=total_emails,
                total_bookmarked=total_bookmarked,
                total_pending=total_pending,
                recent_jobs=recent_jobs,
                recent_emails=recent_emails,
                search_history=search_history,
            )

        except Exception as exc:
            logger.exception("Dashboard error: %s", exc)
            flash('Failed to load dashboard data.', 'danger')
            return render_template(
                'dashboard.html',
                total_jobs=0,
                total_emails=0,
                total_bookmarked=0,
                total_pending=0,
                recent_jobs=[],
                recent_emails=[],
                search_history=[],
            )

    # ---------------------------------------------------------------
    #  3. UPLOAD RESUME  (GET / POST /upload)
    # ---------------------------------------------------------------
    @app.route('/upload', methods=['GET', 'POST'])
    @login_required
    def upload():
        """Upload or replace the user's résumé."""
        # Retrieve current résumé info for display
        current_resume = session.get('resume_path')
        if not current_resume:
            settings = UserSettings.query.filter_by(
                linkedin_email=session.get('linkedin_email')
            ).first()
            if settings and settings.resume_path:
                current_resume = settings.resume_path

        if request.method == 'GET':
            return render_template('upload.html', current_resume=current_resume)

        # --- POST ---
        try:
            if 'resume' not in request.files:
                flash('No file part in the request.', 'danger')
                return redirect(url_for('upload'))

            file = request.files['resume']

            if file.filename == '':
                flash('No file selected.', 'danger')
                return redirect(url_for('upload'))

            if not allowed_file(file.filename):
                flash(
                    'Invalid file type. Allowed: '
                    + ', '.join(Config.ALLOWED_EXTENSIONS),
                    'danger',
                )
                return redirect(url_for('upload'))

            filename = secure_filename(file.filename)
            # Prefix with timestamp to avoid collisions
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            file.save(filepath)
            logger.info("Resume saved to %s", filepath)

            # Update DB & session
            settings = UserSettings.query.filter_by(
                linkedin_email=session.get('linkedin_email')
            ).first()
            if settings:
                settings.resume_path = filepath
            else:
                settings = UserSettings(
                    linkedin_email=session.get('linkedin_email'),
                    gmail_email=session.get('gmail_email'),
                    user_name=session.get('user_name', 'Ritik Raj'),
                    resume_path=filepath,
                )
                db.session.add(settings)

            db.session.commit()
            session['resume_path'] = filepath

            flash('Resume uploaded successfully!', 'success')
            return redirect(url_for('upload'))

        except Exception as exc:
            logger.exception("Upload error: %s", exc)
            db.session.rollback()
            flash('Failed to upload resume. Please try again.', 'danger')
            return redirect(url_for('upload'))

    # ---------------------------------------------------------------
    #  4. SEARCH PAGE  (GET /search)
    # ---------------------------------------------------------------
    @app.route('/search')
    @login_required
    def search():
        """Render the search page with past keyword history."""
        try:
            keyword_history = (
                SearchHistory.query
                .order_by(SearchHistory.searched_at.desc())
                .all()
            )
            return render_template(
                'search.html', keyword_history=keyword_history
            )
        except Exception as exc:
            logger.exception("Search page error: %s", exc)
            return render_template('search.html', keyword_history=[])

    # ---------------------------------------------------------------
    #  5. SEARCH API  (POST /api/search)
    # ---------------------------------------------------------------
    @app.route('/api/search', methods=['POST'])
    @login_required
    def api_search():
        """
        Execute a LinkedIn search for the supplied keyword, scrape
        results, and persist them.

        Expects JSON body: ``{"keyword": "..."}``
        Returns JSON: ``{"success": true, "jobs": [...], "count": N}``
        """
        scraper = None
        try:
            data = request.get_json(silent=True) or {}
            keyword = data.get('keyword', '').strip()

            if not keyword:
                return jsonify({
                    'success': False,
                    'error': 'Keyword is required.',
                }), 400

            logger.info("Starting search for keyword: '%s'", keyword)

            # Initialise scraper with session credentials
            scraper = LinkedInScraper(
                email=session.get('linkedin_email'),
                password=session.get('linkedin_password'),
            )
            scraper.login_linkedin()

            raw_results = scraper.search_jobs(keyword)
            logger.info(
                "Found %d raw results for '%s'", len(raw_results), keyword
            )

            saved_jobs = []
            for result in raw_results:
                try:
                    job = Job(
                        recruiter_name=result.get('recruiter_name'),
                        company_name=result.get('company_name'),
                        role_name=result.get('role_name'),
                        recruiter_url=result.get('recruiter_url'),
                        post_url=result.get('post_url'),
                        email=result.get('email'),
                        source_keyword=keyword,
                    )
                    db.session.add(job)
                    db.session.flush()  # get ID before commit
                    saved_jobs.append(job.to_dict())

                except Exception as detail_exc:
                    logger.warning(
                        "Failed to save a result: %s",
                        detail_exc,
                    )
                    continue

            # Commit all jobs in one transaction
            db.session.commit()

            # Record search history
            history = SearchHistory(
                keyword=keyword,
                results_count=len(saved_jobs),
            )
            db.session.add(history)
            db.session.commit()

            logger.info(
                "Search complete – saved %d jobs for '%s'",
                len(saved_jobs),
                keyword,
            )

            return jsonify({
                'success': True,
                'jobs': saved_jobs,
                'count': len(saved_jobs),
            })

        except Exception as exc:
            db.session.rollback()
            logger.exception("Search API error: %s", exc)
            return jsonify({
                'success': False,
                'error': str(exc),
            }), 500

        finally:
            if scraper:
                try:
                    scraper.close()
                    logger.debug("Scraper closed.")
                except Exception as close_exc:
                    logger.warning("Error closing scraper: %s", close_exc)

    # ---------------------------------------------------------------
    #  6. EMAIL PAGE  (GET /email)
    # ---------------------------------------------------------------
    @app.route('/email')
    @login_required
    def email_page():
        """Show jobs that have an email address but haven't been emailed yet."""
        try:
            pending_jobs = (
                Job.query
                .filter(Job.email_sent == False, Job.email.isnot(None), Job.email != '')  # noqa: E712
                .order_by(Job.scraped_at.desc())
                .all()
            )
            return render_template('email.html', pending_jobs=pending_jobs)

        except Exception as exc:
            logger.exception("Email page error: %s", exc)
            return render_template('email.html', pending_jobs=[])

    # ---------------------------------------------------------------
    #  7. SEND EMAIL API  (POST /api/send-email)
    # ---------------------------------------------------------------
    @app.route('/api/send-email', methods=['POST'])
    @login_required
    def api_send_email():
        """
        Send an outreach email for the given job.

        Expects JSON: ``{"job_id": <int>}``
        """
        try:
            data = request.get_json(silent=True) or {}
            job_id = data.get('job_id')

            if not job_id:
                return jsonify({
                    'success': False,
                    'error': 'job_id is required.',
                }), 400

            job = Job.query.get(job_id)
            if not job:
                return jsonify({
                    'success': False,
                    'error': f'Job with id {job_id} not found.',
                }), 404

            if not job.email:
                return jsonify({
                    'success': False,
                    'error': 'No email address associated with this job.',
                }), 400

            # Build the email
            user_name = session.get('user_name', 'Ritik Raj')
            subject = (
                f"Application for {job.role_name or 'Open Position'} "
                f"at {job.company_name or 'your company'}"
            )
            body = (
                f"Dear {job.recruiter_name or 'Hiring Manager'},\n\n"
                f"I hope this message finds you well. My name is {user_name} "
                f"and I am writing to express my interest in the "
                f"{job.role_name or 'open position'} role "
                f"at {job.company_name or 'your organization'}.\n\n"
                f"I came across this opportunity on LinkedIn and believe my "
                f"skills and experience make me a strong candidate.\n\n"
                f"I have attached my resume for your review. I would welcome "
                f"the opportunity to discuss how I can contribute to your "
                f"team.\n\n"
                f"Thank you for your time and consideration.\n\n"
                f"Best regards,\n{user_name}"
            )

            # Résumé attachment path
            resume_path = session.get('resume_path')
            if not resume_path:
                settings = UserSettings.query.filter_by(
                    linkedin_email=session.get('linkedin_email')
                ).first()
                if settings:
                    resume_path = settings.resume_path

            # Send via Gmail
            sender = GmailSender(
                gmail_email=session.get('gmail_email'),
                app_password=session.get('gmail_app_password'),
            )
            sender.send_email(
                to_email=job.email,
                subject=subject,
                body_html=body,
                resume_path=resume_path,
            )

            # Persist log
            email_log = EmailLog(
                job_id=job.id,
                recipient_email=job.email,
                subject=subject,
                body=body,
                resume_path=resume_path,
                status='sent',
            )
            db.session.add(email_log)

            job.email_sent = True
            db.session.commit()

            logger.info(
                "Email sent to %s for job %d", job.email, job.id
            )

            return jsonify({
                'success': True,
                'message': f'Email sent to {job.email} successfully.',
            })

        except Exception as exc:
            db.session.rollback()
            logger.exception("Send-email API error: %s", exc)
            return jsonify({
                'success': False,
                'error': str(exc),
            }), 500

    # ---------------------------------------------------------------
    #  8. BOOKMARK TOGGLE  (POST /api/bookmark/<job_id>)
    # ---------------------------------------------------------------
    @app.route('/api/bookmark/<int:job_id>', methods=['POST'])
    @login_required
    def api_bookmark(job_id: int):
        """Toggle the bookmarked status of a job."""
        try:
            job = Job.query.get(job_id)
            if not job:
                return jsonify({
                    'success': False,
                    'error': f'Job with id {job_id} not found.',
                }), 404

            job.bookmarked = not job.bookmarked
            db.session.commit()

            logger.info(
                "Job %d bookmarked=%s", job_id, job.bookmarked
            )

            return jsonify({
                'success': True,
                'bookmarked': job.bookmarked,
            })

        except Exception as exc:
            db.session.rollback()
            logger.exception("Bookmark API error: %s", exc)
            return jsonify({
                'success': False,
                'error': str(exc),
            }), 500

    # ---------------------------------------------------------------
    #  9. HISTORY PAGE  (GET /history)
    # ---------------------------------------------------------------
    @app.route('/history')
    @login_required
    def history():
        """Show search history and email logs."""
        try:
            search_records = (
                SearchHistory.query
                .order_by(SearchHistory.searched_at.desc())
                .all()
            )
            email_records = (
                EmailLog.query
                .order_by(EmailLog.sent_at.desc())
                .all()
            )
            return render_template(
                'history.html',
                search_history=search_records,
                email_logs=email_records,
            )

        except Exception as exc:
            logger.exception("History page error: %s", exc)
            return render_template(
                'history.html',
                search_history=[],
                email_logs=[],
            )

    # ---------------------------------------------------------------
    #  10. EXPORT CSV  (GET /export/csv)
    # ---------------------------------------------------------------
    @app.route('/export/csv')
    @login_required
    def export_csv():
        """Export all jobs to a CSV file and return it as a download."""
        try:
            jobs = Job.query.all()
            if not jobs:
                flash('No jobs to export.', 'warning')
                return redirect(url_for('dashboard'))

            df = pd.DataFrame([j.to_dict() for j in jobs])

            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            filename = f"jobs_export_{timestamp}.csv"
            filepath = os.path.join(app.config['EXPORT_FOLDER'], filename)

            df.to_csv(filepath, index=False)
            logger.info("CSV export saved to %s", filepath)

            return send_file(
                filepath,
                mimetype='text/csv',
                as_attachment=True,
                download_name=filename,
            )

        except Exception as exc:
            logger.exception("CSV export error: %s", exc)
            flash('Failed to export CSV.', 'danger')
            return redirect(url_for('dashboard'))

    # ---------------------------------------------------------------
    #  11. EXPORT EXCEL  (GET /export/excel)
    # ---------------------------------------------------------------
    @app.route('/export/excel')
    @login_required
    def export_excel():
        """
        Export all jobs and email logs to a multi-sheet Excel file and
        return it as a download.
        """
        try:
            jobs = Job.query.all()
            email_logs = EmailLog.query.all()

            if not jobs and not email_logs:
                flash('No data to export.', 'warning')
                return redirect(url_for('dashboard'))

            jobs_df = pd.DataFrame(
                [j.to_dict() for j in jobs]
            ) if jobs else pd.DataFrame()

            emails_df = pd.DataFrame(
                [e.to_dict() for e in email_logs]
            ) if email_logs else pd.DataFrame()

            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            filename = f"jobs_export_{timestamp}.xlsx"
            filepath = os.path.join(app.config['EXPORT_FOLDER'], filename)

            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                if not jobs_df.empty:
                    jobs_df.to_excel(writer, sheet_name='Jobs', index=False)
                if not emails_df.empty:
                    emails_df.to_excel(
                        writer, sheet_name='Email Logs', index=False
                    )

            logger.info("Excel export saved to %s", filepath)

            return send_file(
                filepath,
                mimetype=(
                    'application/vnd.openxmlformats-officedocument'
                    '.spreadsheetml.sheet'
                ),
                as_attachment=True,
                download_name=filename,
            )

        except Exception as exc:
            logger.exception("Excel export error: %s", exc)
            flash('Failed to export Excel file.', 'danger')
            return redirect(url_for('dashboard'))

    # ---------------------------------------------------------------
    #  12. LOGOUT  (GET /logout)
    # ---------------------------------------------------------------
    @app.route('/logout')
    def logout():
        """Clear the session and redirect to login."""
        user = session.get('user_name', 'Unknown')
        session.clear()
        logger.info("User '%s' logged out.", user)
        flash('You have been logged out successfully.', 'info')
        return redirect(url_for('login'))


# ===================================================================
#  Error Handlers
# ===================================================================

def _register_error_handlers(app: Flask) -> None:
    """Register custom error handlers on *app*."""

    @app.errorhandler(404)
    def page_not_found(error):
        """Handle 404 Not Found."""
        logger.warning("404 – %s %s", request.method, request.path)
        if request.accept_mimetypes.accept_json and \
                not request.accept_mimetypes.accept_html:
            return jsonify({'error': 'Not found', 'status': 404}), 404
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(error):
        """Handle 500 Internal Server Error."""
        logger.exception("500 – Internal server error: %s", error)
        if request.accept_mimetypes.accept_json and \
                not request.accept_mimetypes.accept_html:
            return jsonify({
                'error': 'Internal server error',
                'status': 500,
            }), 500
        return render_template('500.html'), 500


# ===================================================================
#  Entry Point
# ===================================================================
if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
