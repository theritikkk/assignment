"""
LinkedIn Scraper Module
=======================
Selenium-based automation for LinkedIn job post searching and data extraction.

DISCLAIMER: This module is for EDUCATIONAL/DEMO purposes only.
Do NOT use this for mass scraping, spamming, or any illegal activities.
Respect LinkedIn's Terms of Service and rate limits.
"""

import os
import re
import time
import random
import logging
from datetime import datetime
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    ElementClickInterceptedException,
)
from webdriver_manager.chrome import ChromeDriverManager

from scraper.parser import PostParser

logger = logging.getLogger(__name__)


class LinkedInScraper:
    """
    Selenium-driven scraper that logs into LinkedIn, searches for job-related
    posts, and extracts structured recruiter/role data from the results.

    Usage
    -----
    >>> with LinkedInScraper(email, password) as scraper:
    ...     scraper.login_linkedin()
    ...     results = scraper.search_jobs("python developer", max_results=5)
    """

    # A realistic Chrome user-agent string (Chrome 124 on Windows 10)
    _USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )

    def __init__(self, email: str, password: str) -> None:
        """
        Initialise the scraper with LinkedIn credentials.

        Parameters
        ----------
        email : str
            LinkedIn login email.
        password : str
            LinkedIn login password.
        """
        self.email = email
        self.password = password
        self.driver = None
        self.parser = PostParser()
        self.base_url = "https://www.linkedin.com"
        self.is_logged_in = False
        logger.info("LinkedInScraper initialised (email=%s).", self.email)

    # ------------------------------------------------------------------ #
    #  Context-manager support
    # ------------------------------------------------------------------ #

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False  # Do not suppress exceptions

    # ------------------------------------------------------------------ #
    #  Driver setup
    # ------------------------------------------------------------------ #

    def _setup_driver(self) -> None:
        """
        Create and configure a headless Chrome WebDriver instance with
        anti-detection tweaks (custom UA, removed ``navigator.webdriver``
        flag, etc.).
        """
        chrome_options = Options()

        # Headless mode suitable for servers / CI
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")

        # Anti-detection: disable automation-controlled flag & set UA
        chrome_options.add_argument(
            "--disable-blink-features=AutomationControlled"
        )
        chrome_options.add_argument(f"user-agent={self._USER_AGENT}")

        # Suppress noisy DevTools logs
        chrome_options.add_experimental_option(
            "excludeSwitches", ["enable-automation"]
        )
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # Install / locate ChromeDriver automatically
        driver_path = ChromeDriverManager().install()
        service = Service(driver_path)

        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.set_page_load_timeout(30)
        self.driver.implicitly_wait(10)

        # Remove the ``navigator.webdriver`` flag via CDP
        self.driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": (
                    "Object.defineProperty(navigator, 'webdriver', "
                    "{get: () => undefined})"
                )
            },
        )

        logger.info("Chrome WebDriver set up successfully (headless).")

    # ------------------------------------------------------------------ #
    #  Human-like helpers
    # ------------------------------------------------------------------ #

    def _human_delay(self, min_sec: float = 2, max_sec: float = 5) -> None:
        """
        Sleep for a random duration between *min_sec* and *max_sec* to
        mimic human browsing behaviour.
        """
        delay = random.uniform(min_sec, max_sec)
        logger.debug("Human delay: %.2f s", delay)
        time.sleep(delay)

    def _scroll_page(self, scrolls: int = 3) -> None:
        """
        Scroll down the page incrementally to trigger lazy-loaded content.

        Parameters
        ----------
        scrolls : int
            Number of viewport-height scrolls to perform.
        """
        for i in range(scrolls):
            self.driver.execute_script(
                "window.scrollBy(0, window.innerHeight);"
            )
            logger.debug("Scroll %d/%d completed.", i + 1, scrolls)
            self._human_delay(min_sec=1, max_sec=2)

    # ------------------------------------------------------------------ #
    #  Authentication
    # ------------------------------------------------------------------ #

    def login_linkedin(self) -> None:
        """
        Log into LinkedIn using the stored credentials.

        Raises
        ------
        RuntimeError
            If login fails (invalid credentials, CAPTCHA, 2FA, etc.).
        """
        try:
            self._setup_driver()
            login_url = f"{self.base_url}/login"
            logger.info("Navigating to %s", login_url)
            self.driver.get(login_url)
            self._human_delay(min_sec=2, max_sec=4)

            # --- Enter email -------------------------------------------
            email_field = WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            email_field.clear()
            email_field.send_keys(self.email)
            logger.debug("Email entered.")
            self._human_delay(min_sec=0.5, max_sec=1.5)

            # --- Enter password ----------------------------------------
            password_field = self.driver.find_element(By.ID, "password")
            password_field.clear()
            password_field.send_keys(self.password)
            logger.debug("Password entered.")
            self._human_delay(min_sec=0.5, max_sec=1.5)

            # --- Submit ------------------------------------------------
            try:
                submit_btn = self.driver.find_element(
                    By.CSS_SELECTOR, "button[type='submit']"
                )
            except NoSuchElementException:
                submit_btn = self.driver.find_element(
                    By.CSS_SELECTOR, ".btn__primary--large"
                )
            submit_btn.click()
            logger.debug("Login form submitted.")

            # --- Wait for the feed / nav to confirm login ---------------
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located(
                    (
                        By.CSS_SELECTOR,
                        ".feed-identity-module, .global-nav, "
                        ".scaffold-layout, .search-global-typeahead",
                    )
                )
            )

            self.is_logged_in = True
            logger.info("Successfully logged in to LinkedIn.")

        except TimeoutException:
            self._save_debug_screenshot("login_timeout")
            logger.error(
                "Login timed out — possible CAPTCHA, 2FA, or invalid credentials."
            )
            raise RuntimeError(
                "LinkedIn login timed out. Check credentials, CAPTCHA, or 2FA."
            )

        except WebDriverException as exc:
            self._save_debug_screenshot("login_webdriver_error")
            logger.error("WebDriver error during login: %s", exc)
            raise RuntimeError(f"WebDriver error during login: {exc}") from exc

        except Exception as exc:  # noqa: BLE001
            self._save_debug_screenshot("login_unexpected")
            logger.error("Unexpected error during login: %s", exc, exc_info=True)
            raise RuntimeError(
                f"Unexpected error during LinkedIn login: {exc}"
            ) from exc

    # ------------------------------------------------------------------ #
    #  Job search
    # ------------------------------------------------------------------ #

    def search_jobs(self, keyword: str, max_results: int = 10) -> list[dict]:
        """
        Search LinkedIn for recent posts matching *keyword* and return
        parsed post data.

        Parameters
        ----------
        keyword : str
            Search query (e.g. "python developer hiring").
        max_results : int
            Maximum number of posts to parse and return.

        Returns
        -------
        list[dict]
            Each dict contains keys: recruiter_name, company_name,
            role_name, recruiter_url, post_text, email.

        Raises
        ------
        RuntimeError
            If the scraper is not logged in.
        """
        if not self.is_logged_in:
            raise RuntimeError(
                "Not logged in. Call login_linkedin() first."
            )

        results: list[dict] = []

        try:
            # Build a content-search URL filtered to past 24 h, sorted by
            # date.  URL-encode the keyword.
            encoded_kw = quote_plus(keyword)
            search_url = (
                f"{self.base_url}/search/results/content/"
                f"?keywords={encoded_kw}"
                f"&datePosted=%22past-24h%22"
                f"&sortBy=%22date_posted%22"
            )

            logger.info("Searching LinkedIn for '%s' …", keyword)
            self.driver.get(search_url)
            self._human_delay(min_sec=3, max_sec=5)

            # Scroll to lazy-load more posts
            self._scroll_page(scrolls=3)

            # --- Locate post containers --------------------------------
            post_selectors = [
                "div.feed-shared-update-v2",
                "div.occludable-update",
                "div.update-components-text",
                "div[data-urn]",
            ]

            post_elements = []
            for selector in post_selectors:
                post_elements = self.driver.find_elements(
                    By.CSS_SELECTOR, selector
                )
                if post_elements:
                    logger.info(
                        "Found %d post containers using selector '%s'.",
                        len(post_elements),
                        selector,
                    )
                    break

            if not post_elements:
                logger.warning(
                    "No post containers found for keyword '%s'.", keyword
                )
                return results

            # --- Parse each post (up to max_results) -------------------
            for idx, element in enumerate(post_elements[:max_results]):
                try:
                    outer_html = element.get_attribute("outerHTML")
                    if not outer_html:
                        continue

                    parsed = self.parser.parse_post_html(outer_html)

                    # Try to extract the post's permalink
                    parsed["post_url"] = self._extract_post_url(element)

                    results.append(parsed)
                    logger.debug(
                        "Parsed post %d/%d — recruiter=%s",
                        idx + 1,
                        min(len(post_elements), max_results),
                        parsed.get("recruiter_name", "N/A"),
                    )

                except Exception as exc:  # noqa: BLE001
                    logger.warning(
                        "Failed to parse post %d: %s", idx + 1, exc
                    )
                    continue

            self._human_delay(min_sec=2, max_sec=4)
            logger.info(
                "Search complete — %d results extracted for '%s'.",
                len(results),
                keyword,
            )

        except TimeoutException:
            logger.error("Search page timed out for keyword '%s'.", keyword)
        except WebDriverException as exc:
            logger.error("WebDriver error during search: %s", exc)
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Unexpected error during search: %s", exc, exc_info=True
            )

        return results

    # ------------------------------------------------------------------ #
    #  Single-post scraping
    # ------------------------------------------------------------------ #

    def scrape_post_data(self, post_url: str) -> dict:
        """
        Navigate directly to a LinkedIn post URL and scrape its data.

        Parameters
        ----------
        post_url : str
            Full URL of a LinkedIn post.

        Returns
        -------
        dict
            Parsed post data (recruiter_name, company_name, role_name,
            recruiter_url, post_url, email).
        """
        result: dict = {
            "recruiter_name": "N/A",
            "company_name": "N/A",
            "role_name": "Not Specified",
            "recruiter_url": "",
            "post_url": post_url,
            "email": "",
        }

        try:
            logger.info("Scraping individual post: %s", post_url)
            self.driver.get(post_url)
            self._human_delay(min_sec=3, max_sec=5)

            page_source = self.driver.page_source
            parsed = self.parser.parse_post_html(page_source)

            # Merge parsed data into result, keeping post_url
            result.update(parsed)
            result["post_url"] = post_url

            logger.info(
                "Post scraped — recruiter=%s, role=%s",
                result["recruiter_name"],
                result["role_name"],
            )

        except TimeoutException:
            logger.error("Timed out loading post: %s", post_url)
        except WebDriverException as exc:
            logger.error("WebDriver error scraping post %s: %s", post_url, exc)
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Unexpected error scraping post %s: %s",
                post_url,
                exc,
                exc_info=True,
            )

        return result

    # ------------------------------------------------------------------ #
    #  Cleanup
    # ------------------------------------------------------------------ #

    def close(self) -> None:
        """Quit the WebDriver and release resources."""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("WebDriver closed and resources released.")
            except WebDriverException as exc:
                logger.warning("Error while closing WebDriver: %s", exc)
            finally:
                self.driver = None
                self.is_logged_in = False

    # ------------------------------------------------------------------ #
    #  Private helpers
    # ------------------------------------------------------------------ #

    def _extract_post_url(self, element) -> str:
        """
        Attempt to extract the permalink of a post from its Selenium
        WebElement.
        """
        try:
            # Look for an <a> tag whose href contains "/feed/update/"
            link = element.find_element(
                By.CSS_SELECTOR, "a[href*='/feed/update/']"
            )
            href = link.get_attribute("href")
            if href:
                return href.split("?")[0]
        except NoSuchElementException:
            pass

        # Fallback: data-urn attribute → construct URL manually
        try:
            urn = element.get_attribute("data-urn")
            if urn:
                return f"{self.base_url}/feed/update/{urn}"
        except Exception:  # noqa: BLE001
            pass

        return ""

    def _save_debug_screenshot(self, label: str) -> None:
        """
        Save a screenshot for debugging purposes.  Failures are logged
        but never propagated.
        """
        if not self.driver:
            return
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"debug_{label}_{timestamp}.png"
            filepath = os.path.join(os.getcwd(), filename)
            self.driver.save_screenshot(filepath)
            logger.info("Debug screenshot saved to %s", filepath)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not save debug screenshot: %s", exc)
