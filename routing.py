"""Routing/neighbor-discovery scaffold; disabled until the existing packet protocol is extended."""
class RoutingManager:
    def __init__(self, node_id):
        self.node_id = node_id
        self.neighbors = {}
        self.routes = {}
        self.enabled = False

    def observe_neighbor(self, node_id, rssi, now_ms):
        self.neighbors[node_id] = {"rssi": rssi, "last_seen": now_ms}

    def set_route(self, destination, next_hop, hop_count=1):
        self.routes[destination] = {"next_hop": next_hop, "hop_count": hop_count}

    def get_route(self, destination):
        return self.routes.get(destination)

    def expire_neighbors(self, now_ms, timeout_ms=15000):
        expired = []
        for node_id, info in self.neighbors.items():
            if now_ms - info["last_seen"] > timeout_ms: expired.append(node_id)
        for node_id in expired: del self.neighbors[node_id]
        return expired
