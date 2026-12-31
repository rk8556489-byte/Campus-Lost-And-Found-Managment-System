import re
from datetime import datetime

STOP_WORDS = {
    "a","an","the","and","or","of","in","on","at","near","with","to",
    "is","was","were","found","lost","item","my","i","it","for","by"
}

def tokenize(text):
    """Normalize text and return meaningful words as a set."""
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {word for word in words if word not in STOP_WORDS and len(word) > 1}

def description_similarity(text_a, text_b):
    a, b = tokenize(text_a), tokenize(text_b)
    if not a or not b:
        return 0.0
    # Jaccard similarity: common terms divided by all distinct terms.
    return len(a & b) / len(a | b) * 100

def date_proximity(date_a, date_b):
    try:
        d1 = datetime.strptime(date_a, "%Y-%m-%d").date()
        d2 = datetime.strptime(date_b, "%Y-%m-%d").date()
        days = abs((d1 - d2).days)
        return max(0.0, 100.0 - min(days, 30) / 30 * 100)
    except (ValueError, TypeError):
        return 50.0

def image_similarity(path_a, path_b):
    """Return a simple visual similarity score (0-100), or None if unavailable."""
    if not path_a or not path_b:
        return None
    try:
        from PIL import Image, ImageChops
        with Image.open(path_a) as img_a, Image.open(path_b) as img_b:
            a = img_a.convert("RGB").resize((48, 48))
            b = img_b.convert("RGB").resize((48, 48))
            diff = ImageChops.difference(a, b)
            mean_diff = sum(diff.convert("L").getdata()) / (48 * 48)
            return max(0.0, min(100.0, 100.0 * (1.0 - mean_diff / 255.0)))
    except (OSError, ValueError, ImportError):
        return None

def calculate_match(lost, found):
    """Weighted, explainable score; all component scores range from 0 to 100."""
    desc = description_similarity(
        f"{lost['title']} {lost['description']}",
        f"{found['title']} {found['description']}"
    )
    category = 100.0 if lost["category"].lower() == found["category"].lower() else 0.0
    location = 100.0 if lost["location"].strip().lower() == found["location"].strip().lower() else 0.0
    date = date_proximity(lost["report_date"], found["report_date"])
    text_score = 0.40 * desc + 0.25 * category + 0.25 * location + 0.10 * date
    image = image_similarity(lost.get("image_path"), found.get("image_path"))
    # When both reports include readable pictures, visual similarity contributes 15%.
    score = (0.85 * text_score + 0.15 * image) if image is not None else text_score
    return {
        "score": round(score, 2),
        "description": round(desc, 2),
        "category": category,
        "location": location,
        "date": round(date, 2),
        "image": round(image, 2) if image is not None else None
    }

def find_matches(lost_items, found_items, threshold=25):
    results = []
    for lost in lost_items:
        if lost["status"] == "Recovered":
            continue
        for found in found_items:
            if found["status"] == "Recovered":
                continue
            components = calculate_match(lost, found)
            if components["score"] >= threshold:
                results.append({
                    "lost": lost, "found": found, **components
                })
    return sorted(results, key=lambda result: result["score"], reverse=True)
