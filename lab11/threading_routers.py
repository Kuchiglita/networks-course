from queue import Queue
from threading import Thread, Condition

from routers import Router


class ThreadedNetwork:
    def __init__(self, routers: list[Router]):
        self.routers = {router.id: router for router in routers}
        self.inboxes = {router.id: Queue() for router in routers}

        self.condition = Condition()
        self.pending = 0

        for router in routers:
            self.broadcast(router)

    def broadcast(self, router: Router):
        with self.condition:
            for neigh_id in router.direct_neighbours:
                self.pending += 1
                self.inboxes[neigh_id].put(
                    (router.id, router.costs_vector.copy())
                )

    def worker(self, router: Router):
        inbox = self.inboxes[router.id]

        while True:
            message = inbox.get()

            if message is None:
                return

            sender_id, vector = message

            if router.receive_vector(sender_id, vector):
                self.broadcast(router)

            with self.condition:
                self.pending -= 1

                if self.pending == 0:
                    self.condition.notify_all()

    def run(self):
        threads = [
            Thread(target=self.worker, args=(router,))
            for router in self.routers.values()
        ]

        for thread in threads:
            thread.start()

        with self.condition:
            self.condition.wait_for(lambda: self.pending == 0)

        for inbox in self.inboxes.values():
            inbox.put(None)

        for thread in threads:
            thread.join()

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

    network = ThreadedNetwork([r0, r1, r2, r3])
    network.run()

    for router in network.routers.values():
        print(router)
        print()


if __name__ == "__main__":
    main()