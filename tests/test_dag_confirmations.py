import unittest

from core.dag import DAG
from core.tangle import Tangle
from core.transaction import Transaction

GENESIS = DAG.GENESIS_HASH


class ConfirmationTest(unittest.TestCase):
    def test_child_naming_one_parent_twice_confirms_it_once(self):
        for graph in (DAG(), Tangle()):
            with self.subTest(type(graph).__name__):
                first = Transaction({"n": 1}, GENESIS, GENESIS, "a")
                graph.add_transaction(first)
                graph.add_transaction(Transaction({"n": 2}, first.hash, first.hash, "b"))
                self.assertEqual(graph.confirmations[first.hash], 1)

    def test_child_confirms_two_different_parents_once_each(self):
        for graph in (DAG(), Tangle()):
            with self.subTest(type(graph).__name__):
                a = Transaction({"n": 1}, GENESIS, GENESIS, "a")
                b = Transaction({"n": 2}, GENESIS, GENESIS, "b")
                for tx in (a, b, Transaction({"n": 3}, a.hash, b.hash, "c")):
                    graph.add_transaction(tx)
                self.assertEqual((graph.confirmations[a.hash], graph.confirmations[b.hash]), (1, 1))

    def test_tangle_stats_count_the_nodes(self):
        tangle = Tangle()
        for n, node in enumerate(("a", "a", "b")):
            tangle.add_transaction(Transaction({"n": n}, GENESIS, GENESIS, node))
        self.assertEqual(tangle.get_stats()["nodes"], 2)


if __name__ == "__main__":
    unittest.main()
