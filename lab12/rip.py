
import argparse
import json
from dataclasses import dataclass


RIP_INFINITY = 16


@dataclass
class Route:
    next_hop: str
    metric: int


class Router:
    def __init__(self, ip: str, neighbors: dict[str, int]):
        self.ip = ip
        self.neighbors = neighbors
        self.table: dict[str, Route] = {
            ip: Route(ip, 0)
        }

        for neighbor, cost in neighbors.items():
            if cost < RIP_INFINITY:
                self.table[neighbor] = Route(neighbor, cost)

    def get_vector(self) -> dict[str, int]:
        return {
            destination: route.metric
            for destination, route in self.table.items()
        }

    def update(self, vectors: dict[str, dict[str, int]]) -> bool:
        new_table: dict[str, Route] = {
            self.ip: Route(self.ip, 0)
        }

        for neighbor in sorted(self.neighbors): #  sorts and iterates by keys - ip this time
            cost = self.neighbors[neighbor]

            for destination, metric in vectors[neighbor].items():
                new_metric = cost + metric

                if new_metric >= RIP_INFINITY:
                    continue

                current = new_table.get(destination)

                if current is None or new_metric < current.metric:
                    new_table[destination] = Route(
                        neighbor, new_metric
                    )

        changed = self.table != new_table
        self.table = new_table
        return changed


def load_network(path: str) -> dict[str, Router]:
    with open(path, "r", encoding="utf-8") as file:
        config = json.load(file)

    topology: dict[str, dict[str, int]] = {
        ip: {} for ip in config["routers"]
    }

    if len(topology) != len(config["routers"]):
        raise ValueError("Router IP addresses must be unique")

    for source, destination, cost in config["links"]:
        if source not in topology or destination not in topology:
            raise ValueError("Unknown router in link")

        if source == destination:
            raise ValueError("Self-loops are not allowed")

        if not isinstance(cost, int) or not 1 <= cost <= RIP_INFINITY:
            raise ValueError("Invalid link metric")

        topology[source][destination] = cost
        topology[destination][source] = cost

    return {
        ip: Router(ip, neighbors)
        for ip, neighbors in topology.items()
    }


def simulate(routers: dict[str, Router]) -> int:
    step = 0

    while True:
        step += 1

        vectors = {ip: router.get_vector() for ip, router in routers.items()}

        changed = False

        for router in routers.values():
            neighbor_vectors = {neighbor: vectors[neighbor] for neighbor in router.neighbors}

            changed |= router.update(neighbor_vectors)

        if not changed:
            return step


def print_tables(routers: dict[str, Router]) -> None:
    for router in routers.values():
        print(f"Final state of router {router.ip} table:")
        print(
            f"{'[Source IP]':<18}"
            f"{'[Destination IP]':<18}"
            f"{'[Next Hop]':<18}"
            f"{'[Metric]':>10}"
        )

        for destination, route in sorted(router.table.items()):
            if destination == router.ip:
                continue

            print(
                f"{router.ip:<18}"
                f"{destination:<18}"
                f"{route.next_hop:<18}"
                f"{route.metric:>10}"
            )

        print()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args()

    routers = load_network(args.config)
    steps = simulate(routers)

    print(f"RIP converged after {steps} steps\n")
    print_tables(routers)


if __name__ == "__main__":
    main()
