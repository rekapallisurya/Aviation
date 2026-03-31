"""
Graph Analytics Module — Airline route network and supplier dependency graphs.
Uses NetworkX for graph construction and analysis.
"""
import networkx as nx
from typing import Optional
from dataclasses import dataclass


@dataclass
class GraphMetrics:
    nodes: int
    edges: int
    density: float
    avg_clustering: float
    components: int


class AirlineRouteGraph:
    """
    Builds and analyzes airline route networks.
    Nodes = airports, Edges = routes (weighted by frequency/traffic).
    """

    def __init__(self):
        self.graph = nx.DiGraph()

    def build_from_routes(self, routes: list[dict]):
        """
        Build graph from route data.
        Each route: {origin, destination, airline, frequency, distance_km}
        """
        for route in routes:
            origin = route.get("origin")
            dest = route.get("destination")
            if not origin or not dest:
                continue

            self.graph.add_node(origin, type="airport")
            self.graph.add_node(dest, type="airport")
            
            weight = route.get("frequency", 1)
            if self.graph.has_edge(origin, dest):
                self.graph[origin][dest]["weight"] += weight
                self.graph[origin][dest]["airlines"].add(route.get("airline", "unknown"))
            else:
                self.graph.add_edge(
                    origin, dest,
                    weight=weight,
                    distance_km=route.get("distance_km", 0),
                    airlines={route.get("airline", "unknown")},
                )

    def get_metrics(self) -> GraphMetrics:
        """Overall network metrics."""
        undirected = self.graph.to_undirected()
        return GraphMetrics(
            nodes=self.graph.number_of_nodes(),
            edges=self.graph.number_of_edges(),
            density=round(nx.density(self.graph), 6),
            avg_clustering=round(nx.average_clustering(undirected), 4),
            components=nx.number_weakly_connected_components(self.graph),
        )

    def hub_airports(self, top_n: int = 20) -> list[dict]:
        """Find hub airports by centrality measures."""
        degree = nx.degree_centrality(self.graph)
        betweenness = nx.betweenness_centrality(self.graph, weight="weight")
        pagerank = nx.pagerank(self.graph, weight="weight")

        hubs = []
        for node in self.graph.nodes():
            hubs.append({
                "airport": node,
                "degree_centrality": round(degree.get(node, 0), 4),
                "betweenness_centrality": round(betweenness.get(node, 0), 4),
                "pagerank": round(pagerank.get(node, 0), 6),
                "in_degree": self.graph.in_degree(node),
                "out_degree": self.graph.out_degree(node),
            })

        # Sort by composite score
        for h in hubs:
            h["hub_score"] = round(
                h["degree_centrality"] * 0.4 +
                h["betweenness_centrality"] * 0.3 +
                h["pagerank"] * 0.3, 4
            )

        return sorted(hubs, key=lambda x: x["hub_score"], reverse=True)[:top_n]

    def shortest_path(self, origin: str, destination: str) -> dict:
        """Find shortest path between airports."""
        try:
            path = nx.shortest_path(self.graph, origin, destination, weight="distance_km")
            length = nx.shortest_path_length(self.graph, origin, destination, weight="distance_km")
            return {
                "path": path,
                "hops": len(path) - 1,
                "total_distance_km": round(length, 0),
            }
        except nx.NetworkXNoPath:
            return {"path": [], "hops": -1, "total_distance_km": 0, "error": "No path found"}

    def community_detection(self) -> dict:
        """Detect airport communities (regional clusters)."""
        undirected = self.graph.to_undirected()
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            communities = list(greedy_modularity_communities(undirected))
            return {
                "num_communities": len(communities),
                "communities": [
                    {"id": i, "airports": sorted(list(c)), "size": len(c)}
                    for i, c in enumerate(communities)
                ],
            }
        except Exception:
            return {"num_communities": 0, "communities": []}

    def route_redundancy(self, origin: str, destination: str) -> dict:
        """Analyze route redundancy (number of independent paths)."""
        try:
            paths = list(nx.all_simple_paths(self.graph, origin, destination, cutoff=3))
            return {
                "origin": origin,
                "destination": destination,
                "direct": self.graph.has_edge(origin, destination),
                "alternative_paths": len(paths),
                "paths": [{"route": p, "hops": len(p) - 1} for p in paths[:5]],
            }
        except nx.NetworkXError:
            return {"origin": origin, "destination": destination, "direct": False, "alternative_paths": 0}

    def to_geojson(self) -> dict:
        """Export graph as GeoJSON for map visualization."""
        features = []
        for u, v, data in self.graph.edges(data=True):
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [],  # Would be populated with actual lat/lng
                },
                "properties": {
                    "origin": u,
                    "destination": v,
                    "weight": data.get("weight", 0),
                    "distance_km": data.get("distance_km", 0),
                },
            })
        return {"type": "FeatureCollection", "features": features}


class SupplierDependencyGraph:
    """
    Models supplier-airline dependency relationships.
    Identifies critical suppliers, single points of failure, risk clusters.
    """

    def __init__(self):
        self.graph = nx.Graph()

    def build_from_relationships(self, relationships: list[dict]):
        """
        Build supplier dependency graph.
        Each relationship: {supplier, airline, relationship_type, contract_value}
        """
        for rel in relationships:
            supplier = rel.get("supplier")
            airline = rel.get("airline")
            if not supplier or not airline:
                continue

            self.graph.add_node(supplier, type="supplier", node_type="supplier")
            self.graph.add_node(airline, type="airline", node_type="airline")
            self.graph.add_edge(
                supplier, airline,
                relationship_type=rel.get("relationship_type", "unknown"),
                contract_value=rel.get("contract_value", 0),
            )

    def critical_suppliers(self, top_n: int = 10) -> list[dict]:
        """Identify most critical suppliers by network centrality."""
        suppliers = [n for n, d in self.graph.nodes(data=True) if d.get("node_type") == "supplier"]
        
        betweenness = nx.betweenness_centrality(self.graph)
        degree = nx.degree_centrality(self.graph)

        results = []
        for s in suppliers:
            airline_connections = [
                n for n in self.graph.neighbors(s)
                if self.graph.nodes[n].get("node_type") == "airline"
            ]
            total_contract = sum(
                self.graph[s][a].get("contract_value", 0) for a in airline_connections
            )
            results.append({
                "supplier": s,
                "airline_count": len(airline_connections),
                "total_contract_value": total_contract,
                "betweenness": round(betweenness.get(s, 0), 4),
                "degree": round(degree.get(s, 0), 4),
                "criticality_score": round(
                    betweenness.get(s, 0) * 0.5 + degree.get(s, 0) * 0.5, 4
                ),
            })

        return sorted(results, key=lambda x: x["criticality_score"], reverse=True)[:top_n]

    def single_source_risks(self) -> list[dict]:
        """Find airlines with single-source supplier dependencies."""
        risks = []
        airlines = [n for n, d in self.graph.nodes(data=True) if d.get("node_type") == "airline"]

        for airline in airlines:
            suppliers = list(self.graph.neighbors(airline))
            # Group by relationship type
            by_type: dict[str, list] = {}
            for s in suppliers:
                rel_type = self.graph[airline][s].get("relationship_type", "unknown")
                by_type.setdefault(rel_type, []).append(s)

            for rel_type, supplier_list in by_type.items():
                if len(supplier_list) == 1:
                    risks.append({
                        "airline": airline,
                        "relationship_type": rel_type,
                        "single_supplier": supplier_list[0],
                        "risk_level": "high",
                    })

        return risks

    def get_metrics(self) -> dict:
        suppliers = [n for n, d in self.graph.nodes(data=True) if d.get("node_type") == "supplier"]
        airlines = [n for n, d in self.graph.nodes(data=True) if d.get("node_type") == "airline"]

        return {
            "total_suppliers": len(suppliers),
            "total_airlines": len(airlines),
            "total_relationships": self.graph.number_of_edges(),
            "density": round(nx.density(self.graph), 6),
            "components": nx.number_connected_components(self.graph),
        }
