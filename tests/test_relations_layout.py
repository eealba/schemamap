import unittest

from ui.relations_tab import dependency_levels


class TestDependencyLevels(unittest.TestCase):

    def test_chain(self):
        # C depends on B depends on A -> levels 2,1,0
        deps = {"A": set(), "B": {"A"}, "C": {"B"}}
        levels = dependency_levels(["A", "B", "C"], deps)
        self.assertEqual(levels, {"A": 0, "B": 1, "C": 2})

    def test_depends_on_first_and_second(self):
        # C depends on both A (row0) and B (row1) -> C is row2
        deps = {"A": set(), "B": {"A"}, "C": {"A", "B"}}
        self.assertEqual(dependency_levels(["A", "B", "C"], deps)["C"], 2)

    def test_out_of_group_dependency_ignored(self):
        # B depends on X which is not in the group -> B stays level 0
        deps = {"A": set(), "B": {"X"}}
        self.assertEqual(dependency_levels(["A", "B"], deps), {"A": 0, "B": 0})

    def test_cycle_does_not_recurse_forever(self):
        deps = {"A": {"B"}, "B": {"A"}}
        levels = dependency_levels(["A", "B"], deps)
        # both resolve to a finite level without infinite recursion
        self.assertEqual(set(levels), {"A", "B"})

    def test_independent_all_level_zero(self):
        deps = {"A": set(), "B": set(), "C": set()}
        self.assertEqual(dependency_levels(["A", "B", "C"], deps),
                         {"A": 0, "B": 0, "C": 0})


if __name__ == "__main__":
    unittest.main()
