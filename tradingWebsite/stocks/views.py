import re
from datetime import date, timedelta
from django.utils import timezone

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.loggedin_restriction import loggedin_restriction
from .login_required import login_required
from .models import Portfolio, Stock
from .stock_info import SAMPLE, get_current_stock_price


@loggedin_restriction
def front_page(request):
    return render(request, 'stocks/frontpage.html')


@login_required
def dashboard(request):
    portfolio = Portfolio.objects.get(user=request.user)
    day = portfolio.demo_day
    rows = []
    worth = portfolio.money_left
    for stock in portfolio.stock_set.order_by('name'):
        price = get_current_stock_price(stock.name, day)
        value = price * stock.shares if price else None
        cost = stock.average_cost * stock.shares if stock.average_cost is not None else None
        gain = round(value - cost, 2) if cost is not None and value is not None else None
        rows.append((stock, price, value, cost, gain))
        worth = worth + value if value is not None and worth is not None else None

    today = date(2000, 1, 1) + timedelta(days=day) if settings.LOCAL_DEMO else timezone.localdate()
    if worth is not None:
        portfolio.dailyvalue_set.update_or_create(day=today, defaults={"value": round(worth, 2)})
    history = list(portfolio.dailyvalue_set.order_by("-day")[:90])[::-1]
    points = []
    if history:
        low, high = min(h.value for h in history), max(h.value for h in history)
        for h in history:
            x = 4 + 992 * (h.day-history[0].day).days / max(1,(history[-1].day-history[0].day).days)
            y = 80 if low == high else 144 - 128 * float((h.value-low)/(high-low))
            label = f"Day {(h.day-date(2000,1,1)).days + 1}" if settings.LOCAL_DEMO else h.day.isoformat()
            points.append((round(x,2),round(y,2),label,h.value))
    change = round(worth - float(history[0].value),2) if worth is not None else None
    return render(request, 'stocks/dashboard.html', {
        'rows': rows, 'cash': portfolio.money_left, 'worth': worth, 'points':points,
        'change': change, 'last':points[-1] if points else None,
        'sample': {s:get_current_stock_price(s, day) for s in SAMPLE} if settings.LOCAL_DEMO else {},
    })


@login_required
@require_POST
def advance(request):
    if settings.LOCAL_DEMO:
        from django.db.models import F
        Portfolio.objects.filter(user=request.user).update(demo_day=F("demo_day")+1)
    return redirect("dashboard")


def trade(request, buying):
    symbol = request.POST.get('name', '').strip().upper()
    quantity = request.POST.get('shares', '')
    if not re.fullmatch(r'[A-Z][A-Z.\-]{0,14}', symbol) or not re.fullmatch(r'[1-9][0-9]{0,8}', quantity):
        messages.error(request, 'Enter a ticker and a positive whole number of shares.')
        return redirect('dashboard')
    shares = int(quantity)
    day = Portfolio.objects.get(user=request.user).demo_day
    price = get_current_stock_price(symbol, day)
    if not price:
        messages.error(request, 'Quote unavailable. No trade was made.')
        return redirect('dashboard')
    with transaction.atomic():
        account = Portfolio.objects.select_for_update().get(user=request.user)
        if day != account.demo_day:
            messages.error(request, "Prices changed. Please review the order.")
            return redirect("dashboard")
        position = account.stock_set.filter(name__iexact=symbol).first()
        held = position.shares if position else 0
        delta = shares if buying else -shares
        balance = round(account.money_left - delta * price, 2)
        if balance < 0 or not 0 <= held + delta <= 2147483647:
            messages.error(request, 'Check available cash, share holdings and order size.')
            return redirect('dashboard')
        if held + delta == 0:
            position.delete()
        else:
            position = position or Stock(portfolio=account)
            if buying and (not held or position.average_cost is not None):
                position.average_cost = ((position.average_cost or 0)*held + price*shares)/(held+shares)
            position.name = symbol
            position.shares = held + delta
            position.save()
        account.money_left = balance
        account.save(update_fields=['money_left'])
    action = 'Bought' if buying else 'Sold'
    messages.success(request, f'{action} {shares} {symbol} at ${price:,.2f} each.')
    return redirect('dashboard')


@login_required
@require_POST
def buy(request):
    return trade(request, True)


@login_required
@require_POST
def sell(request):
    return trade(request, False)
