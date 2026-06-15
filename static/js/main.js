/**
 * =========================================================================
 * Automated LinkedIn Job Outreach System — Frontend JavaScript
 * =========================================================================
 * Handles: toasts, loading overlay, AJAX search/email, file upload,
 *          sidebar toggle, tabs, bookmarks, and table updates.
 * =========================================================================
 */

/* ==========================================================================
   Toast Notifications
   ========================================================================== */

/**
 * Show a toast notification.
 * @param {string} message - The message to display.
 * @param {string} type    - 'success' | 'error' | 'warning' | 'info'
 * @param {number} duration - Auto-dismiss time in ms (default 4000).
 */
function showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const icons = {
        success: '✅',
        error:   '❌',
        danger:  '❌',
        warning: '⚠️',
        info:    'ℹ️',
    };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span class="toast-message">${message}</span>
        <button class="toast-close" onclick="dismissToast(this.parentElement)">×</button>
    `;

    container.appendChild(toast);

    // Trigger slide-in
    requestAnimationFrame(() => toast.classList.add('show'));

    // Auto-dismiss
    if (duration > 0) {
        setTimeout(() => dismissToast(toast), duration);
    }
}

/**
 * Dismiss (remove) a toast element with animation.
 * @param {HTMLElement} toast
 */
function dismissToast(toast) {
    if (!toast) return;
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 350);
}

/* ==========================================================================
   Loading Overlay
   ========================================================================== */

/**
 * Show the full-screen loading overlay.
 * @param {string} message - Text displayed below the spinner.
 */
function showLoading(message = 'Processing...') {
    const overlay = document.getElementById('loadingOverlay');
    const text    = document.getElementById('loadingText');
    if (overlay) {
        overlay.classList.add('active');
        if (text) text.textContent = message;
    }
}

/** Hide the loading overlay. */
function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) overlay.classList.remove('active');
}

/* ==========================================================================
   Sidebar Toggle (mobile)
   ========================================================================== */

function toggleSidebar() {
    const sidebar   = document.getElementById('sidebar');
    const hamburger = document.getElementById('hamburger');
    if (sidebar) {
        sidebar.classList.toggle('open');
        if (hamburger) hamburger.classList.toggle('active');
    }
}

/* ==========================================================================
   AJAX: Search Jobs
   ========================================================================== */

/**
 * Execute a LinkedIn job search via the /api/search endpoint.
 * Called by the search page button.
 */
async function searchJobs() {
    const input = document.getElementById('searchKeyword');
    if (!input) return;

    const keyword = input.value.trim();
    if (!keyword) {
        showToast('Please enter a search keyword.', 'warning');
        return;
    }

    showLoading('Searching LinkedIn — this may take a minute…');

    try {
        const response = await fetch('/api/search', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ keyword }),
        });

        const data = await response.json();

        if (data.success) {
            showToast(`Found ${data.count} job(s) for "${keyword}"`, 'success');
            updateResultsTable(data.jobs);
            // Show the results section
            const section = document.getElementById('resultsSection');
            if (section) section.classList.remove('hidden');
            const countEl = document.getElementById('resultsCount');
            if (countEl) countEl.textContent = data.count;
        } else {
            showToast(data.error || 'Search failed.', 'error');
        }
    } catch (err) {
        console.error('Search error:', err);
        showToast('An error occurred while searching. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

/**
 * Fill the search input with a suggested keyword.
 * @param {string} keyword
 */
function fillKeyword(keyword) {
    const input = document.getElementById('searchKeyword');
    if (input) {
        input.value = keyword;
        input.focus();
    }
}

/* ==========================================================================
   AJAX: Send Email
   ========================================================================== */

/**
 * Send an outreach email for a given job.
 * @param {number} jobId - The database ID of the job.
 */
async function sendEmail(jobId) {
    if (!confirm('Send an outreach email for this job posting?')) return;

    showLoading('Sending email…');

    try {
        const response = await fetch('/api/send-email', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_id: jobId }),
        });

        const data = await response.json();

        if (data.success) {
            showToast(data.message || 'Email sent successfully!', 'success');

            // Remove the row from pending table or mark it
            const row = document.querySelector(`tr[data-job-id="${jobId}"]`);
            if (row) {
                row.style.opacity = '0.4';
                row.style.pointerEvents = 'none';
                const btn = row.querySelector('.btn-send-email');
                if (btn) {
                    btn.textContent = '✓ Sent';
                    btn.disabled = true;
                    btn.classList.remove('btn-accent');
                    btn.classList.add('btn-secondary');
                }
            }
        } else {
            showToast(data.error || 'Failed to send email.', 'error');
        }
    } catch (err) {
        console.error('Email error:', err);
        showToast('An error occurred while sending the email.', 'error');
    } finally {
        hideLoading();
    }
}

/* ==========================================================================
   AJAX: Toggle Bookmark
   ========================================================================== */

/**
 * Toggle the bookmarked state of a job.
 * @param {number} jobId - The database ID of the job.
 */
async function toggleBookmark(jobId) {
    try {
        const response = await fetch(`/api/bookmark/${jobId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
        });

        const data = await response.json();

        if (data.success) {
            const btn = document.querySelector(`[data-bookmark-id="${jobId}"]`);
            if (btn) {
                btn.textContent = data.bookmarked ? '★' : '☆';
                btn.title = data.bookmarked ? 'Remove Bookmark' : 'Add Bookmark';
            }
            showToast(
                data.bookmarked ? 'Job bookmarked!' : 'Bookmark removed.',
                'info',
                2000,
            );
        } else {
            showToast(data.error || 'Bookmark failed.', 'error');
        }
    } catch (err) {
        console.error('Bookmark error:', err);
        showToast('Failed to toggle bookmark.', 'error');
    }
}

/* ==========================================================================
   Table Updates
   ========================================================================== */

/**
 * Populate the search results table with jobs returned from the API.
 * @param {Array<Object>} jobs - Array of job objects.
 */
function updateResultsTable(jobs) {
    const tbody = document.getElementById('resultsTableBody');
    if (!tbody) return;

    tbody.innerHTML = '';

    if (!jobs || jobs.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center text-muted" style="padding:40px;">
                    No jobs found. Try a different keyword.
                </td>
            </tr>
        `;
        return;
    }

    jobs.forEach((job, index) => {
        const row = document.createElement('tr');
        row.setAttribute('data-job-id', job.id);
        row.innerHTML = `
            <td>${index + 1}</td>
            <td>${escapeHtml(job.recruiter_name || 'N/A')}</td>
            <td>${escapeHtml(job.company_name || 'N/A')}</td>
            <td>${escapeHtml(job.role_name || 'N/A')}</td>
            <td>${escapeHtml(job.email || 'N/A')}</td>
            <td>
                ${job.post_url
                    ? `<a href="${escapeHtml(job.post_url)}" target="_blank" class="link-external">View ↗</a>`
                    : '—'}
            </td>
            <td>
                <div class="table-actions">
                    <button class="btn btn-icon btn-outline" data-bookmark-id="${job.id}"
                            onclick="toggleBookmark(${job.id})" title="Bookmark">☆</button>
                    ${job.email
                        ? `<button class="btn btn-icon btn-accent btn-send-email"
                                   onclick="sendEmail(${job.id})" title="Send Email">📧</button>`
                        : ''}
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

/* ==========================================================================
   File Upload (Drag & Drop)
   ========================================================================== */

function initFileUpload() {
    const zone  = document.getElementById('uploadZone');
    const input = document.getElementById('resumeInput');
    const info  = document.getElementById('fileSelectedInfo');
    const nameEl = document.getElementById('selectedFileName');

    if (!zone || !input) return;

    // Click to browse
    zone.addEventListener('click', () => input.click());

    // Drag events
    zone.addEventListener('dragover', (e) => {
        e.preventDefault();
        zone.classList.add('drag-over');
    });
    zone.addEventListener('dragleave', () => {
        zone.classList.remove('drag-over');
    });
    zone.addEventListener('drop', (e) => {
        e.preventDefault();
        zone.classList.remove('drag-over');
        if (e.dataTransfer.files.length) {
            input.files = e.dataTransfer.files;
            handleFileSelect(input.files[0]);
        }
    });

    // Normal file selection
    input.addEventListener('change', () => {
        if (input.files.length) {
            handleFileSelect(input.files[0]);
        }
    });

    function handleFileSelect(file) {
        const allowed = ['application/pdf',
                         'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                         'application/msword'];
        if (!allowed.includes(file.type) && !file.name.match(/\.(pdf|docx|doc)$/i)) {
            showToast('Invalid file type. Please upload PDF or DOCX.', 'error');
            input.value = '';
            return;
        }
        if (info)   info.classList.remove('hidden');
        if (nameEl) nameEl.textContent = file.name;
        // Show submit button
        const submitBtn = document.getElementById('uploadSubmitBtn');
        if (submitBtn) submitBtn.classList.remove('hidden');
    }
}

/* ==========================================================================
   Tabs
   ========================================================================== */

function initTabs() {
    const buttons  = document.querySelectorAll('.tab-btn');
    const contents = document.querySelectorAll('.tab-content');
    if (!buttons.length) return;

    buttons.forEach((btn) => {
        btn.addEventListener('click', () => {
            const target = btn.getAttribute('data-tab');
            // Deactivate all
            buttons.forEach(b => b.classList.remove('active'));
            contents.forEach(c => c.classList.remove('active'));
            // Activate target
            btn.classList.add('active');
            const pane = document.getElementById(target);
            if (pane) pane.classList.add('active');
        });
    });
}

/* ==========================================================================
   Utility Functions
   ========================================================================== */

/** Escape HTML to prevent XSS. */
function escapeHtml(text) {
    if (!text) return '';
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
    return String(text).replace(/[&<>"']/g, (m) => map[m]);
}

/** Format an ISO date string to a human-readable form. */
function formatDate(dateString) {
    if (!dateString) return '—';
    const d = new Date(dateString);
    return d.toLocaleDateString('en-US', {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit',
    });
}

/* ==========================================================================
   Send selected emails (bulk)
   ========================================================================== */

async function sendSelectedEmails() {
    const checkboxes = document.querySelectorAll('.email-checkbox:checked');
    if (checkboxes.length === 0) {
        showToast('Please select at least one recipient.', 'warning');
        return;
    }
    if (checkboxes.length > 5) {
        showToast('Maximum 5 emails per session. Please select fewer.', 'warning');
        return;
    }
    if (!confirm(`Send emails to ${checkboxes.length} recipient(s)?`)) return;

    showLoading(`Sending ${checkboxes.length} email(s)…`);
    let sent = 0;
    let failed = 0;

    for (const cb of checkboxes) {
        const jobId = cb.getAttribute('data-job-id');
        try {
            const res = await fetch('/api/send-email', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ job_id: parseInt(jobId) }),
            });
            const data = await res.json();
            if (data.success) {
                sent++;
                const row = cb.closest('tr');
                if (row) {
                    row.style.opacity = '0.4';
                    row.style.pointerEvents = 'none';
                }
            } else {
                failed++;
            }
        } catch {
            failed++;
        }
    }

    hideLoading();
    if (sent > 0) showToast(`Successfully sent ${sent} email(s).`, 'success');
    if (failed > 0) showToast(`Failed to send ${failed} email(s).`, 'error');
}

/* ==========================================================================
   Keyboard shortcut: Enter to search
   ========================================================================== */

function initSearchEnter() {
    const input = document.getElementById('searchKeyword');
    if (input) {
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchJobs();
            }
        });
    }
}

/* ==========================================================================
   Auto-dismiss flash messages
   ========================================================================== */

function autoDismissFlash() {
    const flashes = document.querySelectorAll('.main-content > .toast.show');
    flashes.forEach((toast) => {
        setTimeout(() => dismissToast(toast), 5000);
    });
}

/* ==========================================================================
   Initialization
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    initFileUpload();
    initTabs();
    initSearchEnter();
    autoDismissFlash();

    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', (e) => {
        const sidebar   = document.getElementById('sidebar');
        const hamburger = document.getElementById('hamburger');
        if (sidebar && sidebar.classList.contains('open')) {
            if (!sidebar.contains(e.target) && !hamburger.contains(e.target)) {
                sidebar.classList.remove('open');
                hamburger.classList.remove('active');
            }
        }
    });
});
