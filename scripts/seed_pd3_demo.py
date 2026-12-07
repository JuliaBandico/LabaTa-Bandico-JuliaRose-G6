"""Run with manage.py shell on a fresh LOCAL SQLite database only."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from accounts.models import Shop
from orders.models import Order, OrderItem, Service

assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3", "Demo only: SQLite required"
User = get_user_model()
assert not User.objects.exists(), "Use a fresh local database, never a populated one"
with transaction.atomic():
    shop = Shop.objects.create(name="LabaTa Demo Shop")
    def account(username, role):
        user = User.objects.create_user(username, f"{username}@example.test", "Demo-PD3-Only!927")
        user.profile.role = role
        user.profile.shop = None if role == "admin" else shop
        user.profile.save()
        return user
    admin = account("pd3_admin", "admin")
    owner = account("pd3_owner", "shop_owner")
    staff = account("pd3_staff", "counter_staff")
    customer = account("pd3_customer", "customer")
    other = account("pd3_other_customer", "customer")
    service = Service.objects.create(shop=shop, name="Wash Load", price="60.00")
    order = Order.objects.create(shop=shop, customer=customer, created_by=staff,
                                 total="60.00", cash_rendered="100.00")
    OrderItem.objects.create(order=order, service=service, quantity=1, unit_price="60.00")
print("Test accounts created. Sample order ID:", order.pk)
