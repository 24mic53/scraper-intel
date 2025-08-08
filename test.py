import actions

# Crawl a site (async inside but handled)
actions.crawl("https://www.ynet.co.il", max_pages=5, debug=True)

# Analyze the raw crawl edges into hierarchy + fathers JSON
actions.analyze(debug=True)

# Build and open graph from analysis JSON
actions.graph(debug=True)