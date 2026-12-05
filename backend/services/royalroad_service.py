
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


def fetch_royalroad_metadata(url: str) -> dict:
    parsed = urlparse(url)

    # Only accept Royal Road fiction URLs.
    if (
        parsed.scheme != "https"
        or parsed.hostname not in {"royalroad.com", "www.royalroad.com"}
    ):
        raise ValueError("Please provide a valid Royal Road URL.")

    match = re.match(r"^/fiction/(\d+)", parsed.path)

    if not match:
        raise ValueError("This is not a valid Royal Road fiction URL.")

    fiction_id = match.group(1)

    response = requests.get(
        f"https://www.royalroad.com/fiction/{fiction_id}",
        headers={
            "User-Agent": "NovelNexus/0.1 (book metadata importer)"
        },
        timeout=20,
    )
    response.raise_for_status()

    # Do not accept redirects to unrelated websites.
    final_host = urlparse(response.url).hostname
    if final_host not in {"royalroad.com", "www.royalroad.com"}:
        raise ValueError("Unexpected redirect from Royal Road.")

    soup = BeautifulSoup(response.text, "html.parser")

    title_element = soup.find("h1")
    if not title_element:
        raise ValueError("Could not find the book title.")

    title = title_element.get_text(strip=True)

    # Find the author's profile link after the title.
    author = None

    for link in title_element.find_all_next("a", href=True):
        if re.match(r"^/profile/", link["href"]):
            candidate = link.get_text(strip=True)
            if candidate:
                author = candidate
                break

    # Retrieve the cover image.
    image = soup.find("meta", property="og:image")
    cover_url = image.get("content") if image else None

    # Retrieve the synopsis.
    description = None

    for selector in [
        "div.description",
        ".fiction-description",
        "[itemprop='description']",
    ]:
        element = soup.select_one(selector)
        if element:
            description = element.get_text(" ", strip=True)
            if description:
                break

    if not description:
        meta = (
            soup.find("meta", property="og:description")
            or soup.find("meta", attrs={"name": "description"})
        )
        if meta:
            description = meta.get("content")

    if not description:
        raise ValueError("Could not retrieve the book description.")

    return {
        "title": title,
        "author": author,
        "description": description,
        "cover_url": cover_url,
        "source": "royalroad",
        "external_id": fiction_id,
        "status": "Want to Read",
    }
