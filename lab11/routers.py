import math
from collections import deque


class Router:
    id: int
    direct_neighbours: dict[int, int]
    costs_vector: dict[int, int | float]  # cost is +inf by default
    latest_neighbours_vectors: dict[int, dict[int, int | float]]

    def __init__(self, id: int, direct_neighbours: dict[int, int]):
        self.id = id
        self.direct_neighbours = direct_neighbours.copy()
        self.costs_vector = direct_neighbours.copy()
        self.costs_vector[self.id] = 0
        self.latest_neighbours_vectors = {}

    def __str__(self):
        prefix = f"Router #{self.id}\nHas {len(self.direct_neighbours)} neighbours:"
        neigh_routers = []
        for neigh_id, edge_cost in self.direct_neighbours.items():
            neigh_routers.append(f"Neighbour {neigh_id} with cost {edge_cost}")

        vector = f"Costs vector: {dict(sorted(self.costs_vector.items()))}"
        return "\n".join([prefix, *neigh_routers, vector])

    def update_edge(self, neigh_id: int, cost: int):
        if cost < 0:
            raise ValueError("cost can't be negative")

        if neigh_id not in self.direct_neighbours:
            raise ValueError("Router is not a direct neighbour")

        self.direct_neighbours[neigh_id] = cost
        self.recalculate_distances()

    def receive_vector(self, neigh_id: int, neigh_vector: dict[int, int | float]) -> bool:
        self.latest_neighbours_vectors[neigh_id] = neigh_vector.copy()

        for dest_router in neigh_vector:
            self.costs_vector.setdefault(dest_router, math.inf)

        return self.recalculate_distances()

    def recalculate_distances(self) -> bool:
        changed = False

        for router_id in self.costs_vector:
            if router_id == self.id:
                continue

            min_cost = self.direct_neighbours.get(router_id, math.inf) #  before getting first vector package

            for neigh_id, edge_cost in self.direct_neighbours.items():
                neigh_vector = self.latest_neighbours_vectors.get(neigh_id, {})
                neigh_cost = neigh_vector.get(router_id, math.inf)
                min_cost = min(min_cost, edge_cost + neigh_cost)

            if self.costs_vector[router_id] != min_cost:
                self.costs_vector[router_id] = min_cost
                changed = True

        return changed


class Network:
    def __init__(self, routers: list[Router]):
        self.routers = {router.id: router for router in routers}
        self.messages = deque()

        for router in routers:
            self.broadcast(router)

    def broadcast(self, router: Router):
        for neigh_id in router.direct_neighbours:
            self.messages.append((router.id, neigh_id, router.costs_vector.copy()))

    def run(self):
        while self.messages:
            sender_id, receiver_id, vector = self.messages.popleft()
            receiver = self.routers[receiver_id]

            if receiver.receive_vector(sender_id, vector):
                self.broadcast(receiver)

    def update_edge(self, first_id: int, second_id: int, cost: int):
        first = self.routers[first_id]
        second = self.routers[second_id]

        first.update_edge(second_id, cost)
        second.update_edge(first_id, cost)

        self.broadcast(first)
        self.broadcast(second)


def main():
    r0 = Router(id=0, direct_neighbours={1: 1, 2: 3, 3: 7})
    r1 = Router(id=1, direct_neighbours={0: 1, 2: 1})
    r2 = Router(id=2, direct_neighbours={0: 3, 1: 1, 3: 2})
    r3 = Router(id=3, direct_neighbours={0: 7, 2: 2})

    network = Network([r0, r1, r2, r3])
    network.run()

    for router in network.routers.values():
        print(router)
        print()


if __name__ == "__main__":
    main()