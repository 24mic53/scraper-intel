import asyncio
import json
import os
import webbrowser
from urllib.parse import urlparse, urljoin, urldefrag
from pyvis.network import Network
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

def crawl(start_url, max_pages=100, debug=False, output_file="edges.json"):
    """Run the crawler and save edges to JSON."""
    async def _crawl():
        crawler = SiteIntelCrawler(start_url, max_pages=max_pages, debug=debug)
        edges = await crawler.run()
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(edges, f, indent=2)
        if debug:
            print(f"[✔] Crawl complete. {len(edges)} edges saved to {output_file}")
        return edges
    return asyncio.run(_crawl())


class GraphBuilder:
    def __init__(self, analysis_file="analysis.json", output_file="graph.html", debug=False):
        self.analysis_file = analysis_file
        self.output_file = output_file
        self.debug = debug

    def load_analysis(self):
        try:
            with open(self.analysis_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            if self.debug:
                print(f"[!] Failed to load analysis: {e}")
            return None

    def build_graph(self):
        data = self.load_analysis()
        if not data:
            return

        hierarchy = data.get("hierarchy", {})
        fathers = data.get("fathers", [])

        net = Network(height="1000px", width="100%", directed=True, notebook=False)
        net.barnes_hut()

        for father in fathers:
            net.add_node(
                father,
                label=urlparse(father).path or "/",
                title=father,
                shape="dot",
                size=20,
                hidden=False,
            )
            for child in hierarchy.get(father, []):
                net.add_node(
                    child,
                    label=urlparse(child).path or "/",
                    title=child,
                    shape="dot",
                    size=12,
                    hidden=True,
                )
                net.add_edge(father, child, hidden=True)

        net.write_html(self.output_file)
        self.inject_toggle_script()
        webbrowser.open("file://" + os.path.realpath(self.output_file))
        if self.debug:
            print(f"[✔] Interactive graph saved to {self.output_file}")

    def inject_toggle_script(self):
        js_code = """
<script type="text/javascript">
function toggleChildren(network, nodeId) {
    const connectedEdges = network.body.data.edges.get({
        filter: function (edge) {
            return edge.from === nodeId;
        }
    });

    let show = false;
    connectedEdges.forEach(edge => {
        const childNode = network.body.data.nodes.get(edge.to);
        if (childNode.hidden) show = true;
    });

    connectedEdges.forEach(edge => {
        const childId = edge.to;
        if (show) {
            network.body.data.nodes.update({id: childId, hidden: false});
            network.body.data.edges.update({id: edge.id, hidden: false});
        } else {
            network.body.data.nodes.update({id: childId, hidden: true});
            network.body.data.edges.update({id: edge.id, hidden: true});
        }
    });
}

if (typeof network !== 'undefined') {
    network.on("click", function (params) {
        if (params.nodes.length === 1) {
            toggleChildren(network, params.nodes[0]);
        }
    });
}
</script>
</body>
"""
        with open(self.output_file, "r", encoding="utf-8") as f:
            html = f.read()

        if "</body>" in html:
            html = html.replace("</body>", js_code)
            with open(self.output_file, "w", encoding="utf-8") as f:
                f.write(html)
        else:
            if self.debug:
                print("[!] Warning: </body> tag not found. JS injection skipped.")

def graph(analysis_file="analysis.json", output_file="graph.html", debug=False):
    builder = GraphBuilder(analysis_file, output_file, debug=debug)
    builder.build_graph()


def analyze(data_file="edges.json", analysis_file="analysis.json", debug=False):
    """
    Stub analyze function.
    This should be your function to process raw edges or other data into
    a hierarchy and fathers structure JSON file expected by the graph builder.
    """
    # Example dummy analyzer: converts edges into a simple hierarchy by grouping links by source
    try:
        with open(data_file, "r", encoding="utf-8") as f:
            edges = json.load(f)
    except Exception as e:
        if debug:
            print(f"[!] Failed to load edges for analysis: {e}")
        return

    hierarchy = {}
    fathers = set()
    for src, dst in edges:
        fathers.add(src)
        hierarchy.setdefault(src, []).append(dst)

    analysis = {
        "fathers": list(fathers),
        "hierarchy": hierarchy
    }

    with open(analysis_file, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)

    if debug:
        print(f"[✔] Analysis saved to {analysis_file}")


# Optional: test run when executed directly
if __name__ == "__main__":
    # Example usage
    crawl("https://www.ynet.co.il", max_pages=10, debug=True)
    analyze(debug=True)
    graph(debug=True)
