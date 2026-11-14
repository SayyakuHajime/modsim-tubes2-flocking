import unittest
from analyze_pilot import time_average

class TimeAverageTests(unittest.TestCase):
    def test_constant_series(self):
        self.assertAlmostEqual(time_average([20, 40, 60], [3, 3, 3]), 3)
    def test_irregular_linear_series(self):
        self.assertAlmostEqual(time_average([0, 1, 4], [0, 1, 4]), 2)
    def test_reject_nonmonotonic_time(self):
        with self.assertRaises(ValueError):
            time_average([0, 2, 1], [1, 2, 3])
    def test_reject_insufficient_series(self):
        with self.assertRaises(ValueError):
            time_average([20], [1])

if __name__ == '__main__':
    unittest.main()
