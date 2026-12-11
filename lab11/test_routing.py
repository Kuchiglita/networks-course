import math
import unittest

from routers import Router, Network


class TestRouting(unittest.TestCase):

    def setUp(self):
        self.network = Network([
            Router(id=0, direct_neighbours={1: 1, 2: 3, 3: 7}),
            Router(id=1, direct_neighbours={0: 1, 2: 1}),
            Router(id=2, direct_neighbours={0: 3, 1: 1, 3: 2}),
            Router(id=3, direct_neighbours={0: 7, 2: 2}),
        ])

        self.expected = {
            0: {0: 0, 1: 1, 2: 2, 3: 4},
            1: {0: 1, 1: 0, 2: 1, 3: 3},
            2: {0: 2, 1: 1, 2: 0, 3: 2},
            3: {0: 4, 1: 3, 2: 2, 3: 0},
        }

    def assert_vectors(self, network, expected):
        for router_id, vector in expected.items():
            self.assertEqual(
                network.routers[router_id].costs_vector,
                vector,
                f"Incorrect vector for router {router_id}"
            )

    def test_initial_convergence(self):
        self.network.run()
        self.assert_vectors(self.network, self.expected)

    def test_edge_cost_update(self):
        self.network.run()

        self.network.update_edge(0, 3, 1)
        self.network.run()

        expected = {
            0: {0: 0, 1: 1, 2: 2, 3: 1},
            1: {0: 1, 1: 0, 2: 1, 3: 2},
            2: {0: 2, 1: 1, 2: 0, 3: 2},
            3: {0: 1, 1: 2, 2: 2, 3: 0},
        }

        self.assert_vectors(self.network, expected)

        self.network.update_edge(0, 3, 7)
        self.network.run()

        self.assert_vectors(self.network, self.expected)

    def test_count_to_infinity(self):
        network = Network([
            Router(id=0, direct_neighbours={1: 1}),
            Router(id=1, direct_neighbours={0: 1, 2: 1}),
            Router(id=2, direct_neighbours={1: 1}),
        ])

        network.run()

        self.assertEqual(network.routers[0].costs_vector[2], 2)

        network.update_edge(1, 2, math.inf)

        for _ in range(20):
            self.assertTrue(network.messages)

            sender_id, receiver_id, vector = network.messages.popleft()
            receiver = network.routers[receiver_id]

            if receiver.receive_vector(sender_id, vector):
                network.broadcast(receiver)

        for router_id in (0, 1):
            cost = network.routers[router_id].costs_vector[2]
            self.assertGreater(cost, 10)
            self.assertTrue(math.isfinite(cost))

        self.assertTrue(network.messages)


if __name__ == "__main__":
    unittest.main()