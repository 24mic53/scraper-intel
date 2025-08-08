# run.py
import asyncio
from crawler import SiteIntelCrawler
from graph import GraphBuilder

def main():
    url = input("Enter the domain to crawl (e.g., https://www.ynet.co.il): ").strip()
    max_pages_input = input("Enter max pages to crawl (default = 10): ").strip()
    max_pages = int(max_pages_input) if max_pages_input.isdigit() else 10

    print(f"\n[+] Starting crawl on: {url} (max pages: {max_pages})\n")
    crawler = SiteIntelCrawler(url, max_pages=max_pages, debug=True)
    edges = asyncio.run(crawler.run())

    print(f"\n[+] Crawling finished. {len(edges)} edges discovered.\n")
    print("[+] Building interactive graph...")

    GraphBuilder(edges, output_file="graph.html")
    print("[✓] Graph saved as 'graph.html'. You can open it in your browser.")

if __name__ == "__main__":
    main()
