"""
Post Parser Module
==================
BeautifulSoup-based HTML parsing for extracting structured data from LinkedIn posts.

DISCLAIMER: This module is for EDUCATIONAL/DEMO purposes only.
Do NOT use this for mass scraping, spamming, or any illegal activities.
Respect LinkedIn's Terms of Service and rate limits.
"""

import re
import logging

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class PostParser:
    """
    Parses raw HTML from LinkedIn post containers and extracts
    structured fields: recruiter name, company, role, email, etc.
    """

    # ------------------------------------------------------------------ #
    #  Common job-title keywords used as a fallback when regex patterns
    #  fail to match an explicit "hiring for …" phrase.
    # ------------------------------------------------------------------ #
    _JOB_TITLE_KEYWORDS = [
        "Software Engineer", "Senior Software Engineer", "Staff Engineer",
        "Data Scientist", "Data Analyst", "Data Engineer",
        "Machine Learning Engineer", "ML Engineer", "AI Engineer",
        "Backend Developer", "Frontend Developer", "Full Stack Developer",
        "Fullstack Developer", "Web Developer", "Mobile Developer",
        "DevOps Engineer", "SRE", "Site Reliability Engineer",
        "Cloud Engineer", "Platform Engineer", "Infrastructure Engineer",
        "Product Manager", "Program Manager", "Project Manager",
        "Engineering Manager", "Tech Lead", "Technical Lead",
        "QA Engineer", "Test Engineer", "SDET",
        "Business Analyst", "Solutions Architect", "System Architect",
        "UX Designer", "UI Designer", "Product Designer",
        "Security Engineer", "Cybersecurity Analyst",
        "iOS Developer", "Android Developer", "React Developer",
        "Python Developer", "Java Developer", "Go Developer",
        "Database Administrator", "DBA",
        "Technical Writer", "Scrum Master",
    ]

    # Compiled regex for email extraction
    _EMAIL_RE = re.compile(
        r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    )

    # Domains that should be filtered out as false-positive emails
    _EXCLUDED_EMAIL_DOMAINS = {
        "linkedin.com", "example.com", "test.com",
        "email.com", "domain.com", "company.com",
        "yourcompany.com", "sampleemail.com",
    }

    # ------------------------------------------------------------------ #
    #  Public API
    # ------------------------------------------------------------------ #

    def parse_post_html(self, html: str) -> dict:
        """
        Parse a single LinkedIn post's outer HTML and return a dict of
        extracted fields.

        Parameters
        ----------
        html : str
            Raw outer-HTML of a LinkedIn post container element.

        Returns
        -------
        dict
            Keys: recruiter_name, company_name, role_name,
                  recruiter_url, post_text, email
        """
        result = {
            "recruiter_name": "N/A",
            "company_name": "N/A",
            "role_name": "Not Specified",
            "recruiter_url": "",
            "post_text": "",
            "email": "",
        }

        try:
            soup = BeautifulSoup(html, "html.parser")

            # --- Recruiter name -------------------------------------------
            result["recruiter_name"] = self._extract_recruiter_name(soup)

            # --- Company / headline ---------------------------------------
            result["company_name"] = self._extract_company_name(soup)

            # --- Post body text -------------------------------------------
            post_text = self._extract_post_text(soup)
            result["post_text"] = post_text

            # --- Role from post text --------------------------------------
            result["role_name"] = self.extract_role_from_text(post_text)

            # --- Recruiter profile URL ------------------------------------
            result["recruiter_url"] = self._extract_recruiter_url(soup)

            # --- Email from post text -------------------------------------
            result["email"] = self.extract_emails(post_text)

            logger.debug(
                "Parsed post — recruiter=%s, company=%s, role=%s",
                result["recruiter_name"],
                result["company_name"],
                result["role_name"],
            )

        except Exception as exc:  # noqa: BLE001
            logger.error("Error parsing post HTML: %s", exc, exc_info=True)

        return result

    # ------------------------------------------------------------------ #
    #  Email extraction
    # ------------------------------------------------------------------ #

    def extract_emails(self, text: str) -> str:
        """
        Extract the first *valid* email address from ``text``.

        Filters out known false-positive domains (e.g. @linkedin.com,
        @example.com).

        Parameters
        ----------
        text : str
            Free-form text (e.g. post body).

        Returns
        -------
        str
            The first valid email found, or ``''`` if none.
        """
        if not text:
            return ""

        matches = self._EMAIL_RE.findall(text)

        for email in matches:
            domain = email.split("@", 1)[1].lower()
            if domain not in self._EXCLUDED_EMAIL_DOMAINS:
                logger.debug("Extracted email: %s", email)
                return email

        return ""

    # ------------------------------------------------------------------ #
    #  Role extraction
    # ------------------------------------------------------------------ #

    def extract_role_from_text(self, text: str) -> str:
        """
        Attempt to extract a job-role name from free-form post text.

        Strategy (in order of priority):
        1. Regex patterns like "hiring for <role>" / "opening for <role>".
        2. Keyword scan against a curated list of common job titles.

        Parameters
        ----------
        text : str
            The body text of a LinkedIn post.

        Returns
        -------
        str
            Extracted role name, or ``'Not Specified'``.
        """
        if not text:
            return "Not Specified"

        # --- Strategy 1: explicit "hiring for …" style phrases ----------
        hiring_patterns = [
            r"(?:hiring|looking)\s+for\s+(?:a|an)?\s*(.+?)(?:[.!,\n]|$)",
            r"(?:opening|position|role|opportunity)\s+(?:for|of|as)\s+(?:a|an)?\s*(.+?)(?:[.!,\n]|$)",
            r"(?:role|position)\s*:\s*(.+?)(?:[.!,\n]|$)",
            r"(?:job\s+title)\s*:\s*(.+?)(?:[.!,\n]|$)",
            r"(?:we\s+are\s+looking\s+for)\s+(?:a|an)?\s*(.+?)(?:[.!,\n]|$)",
            r"(?:seeking)\s+(?:a|an)?\s*(.+?)(?:[.!,\n]|$)",
        ]

        for pattern in hiring_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                role = self.clean_text(match.group(1))
                # Sanity check: role should be between 3 and 80 chars
                if 3 <= len(role) <= 80:
                    logger.debug("Role extracted via regex: %s", role)
                    return role

        # --- Strategy 2: keyword scan -----------------------------------
        text_lower = text.lower()
        for title in self._JOB_TITLE_KEYWORDS:
            if title.lower() in text_lower:
                logger.debug("Role extracted via keyword match: %s", title)
                return title

        return "Not Specified"

    # ------------------------------------------------------------------ #
    #  Text cleaning
    # ------------------------------------------------------------------ #

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Strip leading/trailing whitespace, collapse internal whitespace,
        and remove stray newlines.

        Parameters
        ----------
        text : str
            Raw text to clean.

        Returns
        -------
        str
            Cleaned text.
        """
        if not text:
            return ""
        # Replace newlines / tabs with a single space
        text = re.sub(r"[\n\r\t]+", " ", text)
        # Collapse multiple spaces
        text = re.sub(r"\s{2,}", " ", text)
        return text.strip()

    # ------------------------------------------------------------------ #
    #  Private helpers
    # ------------------------------------------------------------------ #

    def _extract_recruiter_name(self, soup: BeautifulSoup) -> str:
        """Try multiple CSS selectors to locate the post author's name."""
        selectors = [
            "span.feed-shared-actor__name",
            "span.update-components-actor__name",
            ".feed-shared-actor__name .visually-hidden",
            "a.app-aware-link span[dir='ltr']",
            ".update-components-actor__title span[dir='ltr']",
        ]
        for selector in selectors:
            tag = soup.select_one(selector)
            if tag and tag.get_text(strip=True):
                return self.clean_text(tag.get_text(strip=True))

        # Fallback: first <a> that looks like a profile link
        profile_link = soup.find("a", href=re.compile(r"/in/"))
        if profile_link:
            name_text = profile_link.get_text(strip=True)
            if name_text:
                return self.clean_text(name_text)

        return "N/A"

    def _extract_company_name(self, soup: BeautifulSoup) -> str:
        """Try multiple CSS selectors for the author's headline/company."""
        selectors = [
            "span.feed-shared-actor__description",
            "span.update-components-actor__description",
            ".feed-shared-actor__sub-description",
            ".update-components-actor__subtitle",
        ]
        for selector in selectors:
            tag = soup.select_one(selector)
            if tag and tag.get_text(strip=True):
                return self.clean_text(tag.get_text(strip=True))

        return "N/A"

    def _extract_post_text(self, soup: BeautifulSoup) -> str:
        """Extract the main body text of the post."""
        selectors = [
            "div.feed-shared-text",
            "span.feed-shared-text__text-view",
            "div.update-components-text",
            "span.break-words",
        ]
        for selector in selectors:
            tag = soup.select_one(selector)
            if tag and tag.get_text(strip=True):
                return self.clean_text(tag.get_text(strip=True))

        return ""

    def _extract_recruiter_url(self, soup: BeautifulSoup) -> str:
        """Extract the profile URL of the post author."""
        # Look for the actor-name link first
        actor_link_selectors = [
            "a.feed-shared-actor__container-link",
            "a.update-components-actor__container-link",
            "a.app-aware-link[href*='/in/']",
        ]
        for selector in actor_link_selectors:
            tag = soup.select_one(selector)
            if tag and tag.get("href"):
                href = tag["href"]
                # Normalise: strip query params for cleanliness
                return href.split("?")[0]

        # Fallback: any link pointing to a profile
        profile_link = soup.find("a", href=re.compile(r"/in/"))
        if profile_link and profile_link.get("href"):
            return profile_link["href"].split("?")[0]

        return ""
