from flask import Flask, request, jsonify, send_file
import asyncio
from crawler import SiteIntelCrawler
from graph import GraphBuilder


app = Flask(__name__)

@app.route("/crawl", methods=["POST"])
def crawl_site():
    data = request.get_json()
    url = data.get("url")
    max_pages = data.get("max_pages", 10)
    debug = data.get("debug", False)

    if not url:
        return jsonify({"error": "Missing 'url' in request"}), 400

    crawler = SiteIntelCrawler(url, max_pages=max_pages, debug=debug)

    try:
        result = asyncio.run(crawler.run())
    except Exception as e:
        return jsonify({"error": "Crawling failed", "details": str(e)}), 500

    # Build graph from crawl edges
    edges = []
    sitemap = result.get("sitemap", {})
    for src, targets in sitemap.items():
        for dst in targets:
            edges.append((src, dst))

    G = build_graph(edges)

    try:
        img_path = "site_graph.png"
        build_graph(G, save_path=img_path, show=False)
    except Exception as e:
        if debug:
            print(f"[flask] ERROR drawing graph: {e}")

    # Return crawl data + graph image path
    return jsonify({
        "status": "done",
        "nodes": list(G.nodes),
        "edges": edges,
        "graph_image": img_path,
        "sitemap": sitemap,
        "apis": result.get("apis", [])
    })

@app.route("/graph")
def get_graph_image():
    img_path = "site_graph.png"
    return send_file(img_path, mimetype='image/png')

if __name__ == "__main__":
    app.run(debug=True)



