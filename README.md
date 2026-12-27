# Paper trading

Start with $100,000 in virtual cash, place simulated buy and sell orders, and track the value of each position. Each Django account has its own portfolio.

![Dashboard after buying four stocks and selling part of one position](docs/dashboard.png)

[Watch the 10-second trading demo](docs/demo.mp4)

## Run the local demo

Use Python 3.12 in a fresh virtual environment.

```sh
cd tradingWebsite
python -m pip install -r requirements-local.txt
export LOCAL_DEMO=1
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Open [the dashboard](http://127.0.0.1:8000/), create a local account and select a sample ticker. Use **Next day** to advance five simulated quotes. Their movements are repeatable and require no credentials. SQLite stores the account between sessions. Keep demo mode on localhost and use a throwaway password.

## Order handling

[Order logic](tradingWebsite/stocks/views.py) checks quantities, cash and available shares before updating the account and holdings in one transaction. Selling the remaining shares closes a position. When a quote is missing the dashboard withholds the total. Run `python manage.py test stocks` in demo mode to check normal trades and rejected orders.

Running outside local mode requires `LOCAL_DEMO` unset, `API_KEY`, `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` and `DATABASE_URL` plus a database driver for the chosen database. Orders remain simulated. This is a practice app with floating-point balances and no brokerage integration.

## Reading the chart

Each holding tracks its weighted average purchase price. Selling shares keeps that average unchanged. Cost and unrealized gain refer to the shares still held. Purchases predating the cost field show an unknown basis until that position is closed.

The chart uses one total per account per observed day and shows up to 90 observations. Reloading replaces the current day’s value. No individual trades are logged. In quote mode, days without a dashboard visit or complete quotes have no snapshot.
