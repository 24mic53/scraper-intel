import asyncio
import json
from urllib.parse import urlparse, urljoin, urldefrag
from playwright.async_api import async_playwright


class SiteIntelCrawler:
    def __init__(self, start_url, max_pages=100, debug=False):
        self.start_url = start_url
        self.base_domain = urlparse(start_url).netloc
        self.max_pages = max_pages
        self.visited = set()
        self.to_visit = asyncio.Queue()
        self.edges = []
        self.debug = debug
        self.queued = set()

    def is_internal(self, url):
        try:
            return urlparse(url).netloc == self.base_domain
        except Exception:
            return False

    def normalize_url(self, base_url, link):
        # Join relative URLs with base and remove fragments
        joined = urljoin(base_url, link)
        normalized, _ = urldefrag(joined)
        return normalized

    async def crawl_page(self, page, url):
        try:
            await page.goto(url, timeout=15000)
            await page.wait_for_timeout(1000)

            links = await page.eval_on_selector_all("a[href]", "els => els.map(el => el.getAttribute('href'))")
            if self.debug:
                print(f"[+] Found {len(links)} links on {url}")

            internal_links = set()
            for link in links:
                if not link:
                    continue
                normalized_link = self.normalize_url(url, link)
                if self.is_internal(normalized_link):
                    internal_links.add(normalized_link)

            if self.debug:
                print(f"[+] Found {len(internal_links)} internal links on {url}")

            for link in internal_links:
                self.edges.append((url, link))
                if link not in self.visited and link not in self.queued and (len(self.visited) + self.to_visit.qsize()) < self.max_pages:
                    await self.to_visit.put(link)
                    self.queued.add(link)

        except Exception as e:
            if self.debug:
                print(f"[!] Failed to crawl {url}: {e}")

    async def run(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            await self.to_visit.put(self.start_url)
            self.queued.add(self.start_url)

            while not self.to_visit.empty() and len(self.visited) < self.max_pages:
                url = await self.to_visit.get()
                if url in self.visited:
                    continue
                self.visited.add(url)
                if self.debug:
                    print(f"[+] Crawling: {url}")
                await self.crawl_page(page, url)

            await browser.close()
            return self.edges


async def main():
    crawler = SiteIntelCrawler("https://www.ynet.co.il", max_pages=10, debug=True)
    edges = await crawler.run()

    # Save edges to JSON
    with open("edges.json", "w", encoding="utf-8") as f:
        json.dump(edges, f, indent=2)

    print(f"[✔] Crawl complete. {len(edges)} edges saved to edges.json")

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


if __name__ == "__main__":
    asyncio.run(main())
