"""Offline parser for ANAPEC search-page link discovery. No HTTP client."""
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

BASE = "https://www.anapec.org"
SEARCH_URL = BASE + "/sigec-app-rv/fr/chercheurs/resultat_recherche/tout:all"
DETAIL = re.compile(r"/sigec-app-rv/fr/entreprises/bloc_offre_home/([0-9]+)/resultat_recherche/?")
PAGE = re.compile(r"/sigec-app-rv/(?:fr/)?chercheurs/resultat_recherche/page:([1-9][0-9]*)/tout:all/language:fr/?")

class SearchParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.jobs = {}
        self.pages = {}

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if not href:
            return
        try:
            url = urlsplit(urljoin(SEARCH_URL, href))
            if url.scheme != "https" or url.netloc != "www.anapec.org" or url.query:
                return
        except ValueError:
            return
        detail = DETAIL.fullmatch(url.path)
        page = PAGE.fullmatch(url.path)
        if detail:
            self.jobs[detail[1]] = BASE + url.path.rstrip("/")
        elif page:
            self.pages[int(page[1])] = BASE + url.path.rstrip("/")

def parse_search(html):
    if not isinstance(html, str) or len(html) > 5_000_000:
        raise ValueError("Expected bounded HTML text")
    parser = SearchParser()
    parser.feed(html)
    parser.close()
    return {
        "jobs": [{"external_job_id": key, "original_url": value}
                 for key, value in sorted(parser.jobs.items())],
        "pages": [{"page": key, "url": value}
                  for key, value in sorted(parser.pages.items())],
        "status": "links_found" if parser.jobs else "unverified_empty",
    }
