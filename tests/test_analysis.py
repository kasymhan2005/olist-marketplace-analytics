import unittest
import pandas as pd
from analysis import cohort_retention, impact_score, prepare_purchases


class TestAnalytics(unittest.TestCase):
    def test_cohort_observed_zero_vs_future(self):
        data = pd.DataFrame({
            "customer_unique_id": ["A", "B", "A", "C"],
            "purchase_month": pd.PeriodIndex(
                ["2018-01", "2018-01", "2018-03", "2018-02"], freq="M"
            ),
        })
        counts, retention = cohort_retention(data, pd.Period("2018-03"))
        jan = pd.Period("2018-01")
        feb = pd.Period("2018-02")
        self.assertEqual(counts.loc[jan, 0], 2)
        self.assertEqual(retention.loc[jan, 1], 0)
        self.assertEqual(retention.loc[jan, 2], 50)
        self.assertTrue(pd.isna(retention.loc[feb, 2]))

    def test_order_grain_and_status(self):
        orders = pd.DataFrame({
            "order_id": ["a", "b", "c"],
            "customer_id": ["x", "y", "z"],
            "order_status": ["approved", "delivered", "canceled"],
            "order_approved_at": pd.to_datetime(
                ["2018-01-01", None, "2018-01-01"]
            ),
            "order_purchase_timestamp": pd.to_datetime(
                ["2018-01-01"] * 3
            ),
        })
        customers = pd.DataFrame({
            "customer_id": ["x", "y", "z"],
            "customer_unique_id": ["A", "A", "B"],
        })
        items = pd.DataFrame({
            "order_id": ["a", "a", "b", "c"],
            "price": [10, 20, 5, 999],
        })
        _, purchase = prepare_purchases(orders, customers, items)
        self.assertEqual(len(purchase), 2)
        self.assertEqual(purchase.order_value.sum(), 35)
        self.assertEqual(purchase.customer_unique_id.nunique(), 1)

    def test_impact_boundaries(self):
        for orders, score in [(0, 1), (50, 1), (51, 2),
                              (350, 3), (351, 4), (480, 4),
                              (25551, 10)]:
            self.assertEqual(impact_score(orders), score)


if __name__ == "__main__":
    unittest.main()
