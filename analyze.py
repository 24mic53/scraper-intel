import json
from urllib.parse import urlparse

def normalize_url(url):
    """Remove trailing slashes for consistent comparison."""
    return url.rstrip('/')

def get_path_segments(url):
    """Return the path segments as a list, ignoring empty."""
    parsed = urlparse(url)
    return [seg for seg in parsed.path.split('/') if seg]

def build_hierarchy(urls):
    """
    Build hierarchy dictionary and fathers list.
    """
    urls = list(set(normalize_url(u) for u in urls))  # unique normalized URLs
    hierarchy = {}
    fathers_set = set()

    # Map from URL to path segments for efficiency
    url_segments = {url: get_path_segments(url) for url in urls}

    for father in urls:
        father_segs = url_segments[father]
        children = []

        for candidate in urls:
            if candidate == father:
                continue
            candidate_segs = url_segments[candidate]

            # Check if candidate is exactly one level deeper than father and starts with father's path
            if (len(candidate_segs) == len(father_segs) + 1 and
                candidate_segs[:len(father_segs)] == father_segs):
                children.append(candidate)

        if children:
            fathers_set.add(father)
            hierarchy[father] = sorted(children)

    # Some URLs may have no children, but might still be a father if root or special case
    fathers = sorted(fathers_set)

    return {
        "fathers": fathers,
        "hierarchy": hierarchy
    }


def main():
    # Load your crawled URLs (edges or nodes) here
    # For example, edges.json contains pairs [from, to]
    try:
        with open("edges.json", "r", encoding="utf-8") as f:
            edges = json.load(f)
    except Exception as e:
        print(f"[!] Failed to load edges.json: {e}")
        return

    # Extract all unique URLs from edges
    urls = set()
    for src, dst in edges:
        urls.add(src.rstrip('/'))
        urls.add(dst.rstrip('/'))

    print(f"[+] Total unique URLs found: {len(urls)}")

    analysis = build_hierarchy(list(urls))

    # Save to analysis.json
    with open("analysis.json", "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)

    print("[✔] Analysis complete. Saved to analysis.json")

if __name__ == "__main__":
    main()
