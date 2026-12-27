from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from .models import Portfolio


@override_settings(LOCAL_DEMO=True)
class TradingTests(TestCase):
    def setUp(self):
        user = User.objects.create_user("tester")
        self.account = Portfolio.objects.create(user=user, money_left=1000)
        self.client.force_login(user)

    def order(self, side, shares, symbol="aapl"):
        self.client.post(f"/{side}/", {"name": symbol, "shares": shares})
        self.account.refresh_from_db()

    def test_full_sale(self):
        self.order("buy", 3)
        self.order("sell", 1, "AAPL")
        self.assertEqual(self.account.money_left, 615.10)
        self.assertEqual(self.account.stock_set.get().shares, 2)
        self.order("sell", 2)
        self.assertEqual(self.account.money_left, 1000)
        self.assertFalse(self.account.stock_set.exists())

    def test_rejected_orders_leave_account_unchanged(self):
        self.order("buy", 1)
        for quantity in (-1, "1.5", 0, "", 99):
            for side in ("buy", "sell"):
                self.order(side, quantity)
        self.order("buy", 1, "UNKNOWN")
        self.assertEqual(self.account.money_left, 807.55)
        self.assertEqual(self.account.stock_set.get().shares, 1)

    def test_average_cost_and_daily_history(self):
        self.order("buy", 2)
        self.client.get("/dashboard/")
        self.client.post("/advance/")
        self.order("buy", 3)
        row = self.client.get("/dashboard/").context["rows"][0]
        average = (192.45*2 + row[1]*3)/5
        self.assertAlmostEqual(row[0].average_cost, average)
        self.order("sell", 2)
        row = self.client.get("/dashboard/").context["rows"][0]
        self.assertAlmostEqual(row[3], average*3)
        self.assertEqual(row[4], round(3*(row[1]-average),2))
        self.assertEqual(self.account.dailyvalue_set.count(),2)
