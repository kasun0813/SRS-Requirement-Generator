import os

import requests
from dotenv import load_dotenv

load_dotenv()

SEARCH_URL = "https://api.unsplash.com/search/photos"
# A new Unsplash key allows 50 requests an hour, and each photo needs 2
MAX_PHOTOS_PER_RUN = 20
# Unsplash asks every app to add its name to the links back to it
REFERRAL = "?utm_source=srs_generator&utm_medium=referral"


def _descriptions(value) -> list[str]:
    """Every photo description in the prototype, in the order the screens use them."""
    if isinstance(value, list):
        return [text for item in value for text in _descriptions(item)]
    if isinstance(value, dict):
        own = [value[key] for key in ("cover_image", "image") if isinstance(value.get(key), str)]
        return own + _descriptions(list(value.values()))
    return []


def _get(url: str, params: dict | None = None) -> dict:
    headers = {
        "Authorization": f"Client-ID {os.getenv('UNSPLASH_ACCESS_KEY')}",
        "Accept-Version": "v1",
    }
    response = requests.get(url, headers=headers, params=params, timeout=15)
    if response.status_code in (403, 429):
        raise requests.HTTPError("Unsplash refused. The hourly limit may be used up")
    if response.status_code == 401:
        raise requests.HTTPError("Unsplash did not accept UNSPLASH_ACCESS_KEY")
    response.raise_for_status()
    return response.json()


def _find(description: str, used: set[str]) -> dict:
    """Return the best photo that no other description uses yet, or {} when there is none."""
    params = {
        "query": description,
        "orientation": "landscape",
        "content_filter": "high",
        "per_page": 10,
    }
    results = _get(SEARCH_URL, params)["results"]
    photo = next((p for p in results if p["links"]["html"] not in used), None)
    if not photo:
        return {}
    # Unsplash wants to know which photos are really used, so the photographer gets the credit
    _get(photo["links"]["download_location"])
    return {
        "small": photo["urls"]["small"],
        "large": photo["urls"]["regular"],
        "page": photo["links"]["html"],
        "photographer": photo["user"]["name"],
        "profile": photo["user"]["links"]["html"] + REFERRAL,
        "alt": photo.get("alt_description") or description,
    }


def add_photos(prototype: dict) -> dict:
    """Find a photo for each new description. Without one, the prototype shows an icon."""
    photos = dict(prototype.get("photos") or {})
    descriptions = [d for d in dict.fromkeys(_descriptions(prototype)) if d.strip()]
    new = [d for d in descriptions if d not in photos]
    used = {photo["page"] for photo in photos.values() if photo}

    if os.getenv("UNSPLASH_ACCESS_KEY"):
        for description in new[:MAX_PHOTOS_PER_RUN]:
            try:
                photos[description] = _find(description, used)
            except requests.RequestException as error:
                # Photos are optional, so keep the finished screens and try again later
                print(f"Photo search stopped: {error}")
                break
            used.add(photos[description].get("page", ""))
    elif new:
        print("No UNSPLASH_ACCESS_KEY in .env, so the prototype uses icons instead of photos")

    missing = sum(d not in photos for d in descriptions)
    return {**prototype, "photos": photos, "missing_photos": missing}
