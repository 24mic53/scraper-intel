import json
import os
import webbrowser
from pyvis.network import Network
from urllib.parse import urlparse

class GraphBuilder:
    def __init__(self, analysis_file="analysis.json", output_file="graph.html"):
        self.analysis_file = analysis_file
        self.output_file = output_file

    def load_analysis(self):
        try:
            with open(self.analysis_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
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

        # Add father nodes (visible)
        for father in fathers:
            net.add_node(
                father,
                label=urlparse(father).path or "/",
                title=father,
                shape="dot",
                size=20,
                hidden=False,
            )
            # Add children (hidden initially)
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
        print(f"[✔] Interactive graph saved to {self.output_file}")

    def inject_toggle_script(self):
        js_code = """
<script type="text/javascript">
function toggleChildren(network, nodeId) {
    console.log("Toggling children of node:", nodeId);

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
            console.log("Node clicked:", params.nodes[0]);
            toggleChildren(network, params.nodes[0]);
        }
    });
} else {
    console.warn("Network object not found for event binding");
}
</script>
</body>
"""
        with open(self.output_file, "r", encoding="utf-8") as f:
            html = f.read()

        if "</body>" in html:
            html = html.replace("</body>", js_code)
        else:
            print("[!] Warning: </body> tag not found. JS injection skipped.")
            return

        with open(self.output_file, "w", encoding="utf-8") as f:
            f.write(html)

if __name__ == "__main__":
    graph = GraphBuilder()
    graph.build_graph()
