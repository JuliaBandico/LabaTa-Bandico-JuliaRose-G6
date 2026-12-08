"""Opt-in fake data for the dedicated school demonstration database."""
import os
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from accounts.models import Shop
from orders.models import Order, OrderItem, Service


class Command(BaseCommand):
    help = 'Create demo accounts and orders in an empty, dedicated demonstration database.'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        User = get_user_model()
        roles = {'demo_admin': 'admin', 'demo_owner': 'shop_owner',
                 'demo_staff': 'counter_staff', 'demo_customer': 'customer'}
        existing = list(User.objects.values_list('username', flat=True))
        if existing:
            if set(roles).issubset(existing):
                self.stdout.write('Demo accounts already exist; no data or passwords changed.')
                return
            raise CommandError('Refusing to seed a non-empty database.')
        if Shop.objects.exists() or Order.objects.exists() or Service.objects.exists():
            raise CommandError('Refusing to seed existing shop data.')
        password = os.environ.get('DEMO_PASSWORD', '')
        validate_password(password)
        shop = Shop.objects.create(name='LabaTa Demonstration Shop')
        users = {}
        for username, role in roles.items():
            user = User.objects.create_user(username=username, email=f'{username}@example.test', password=password)
            user.profile.role = role
            user.profile.shop = None if role == 'admin' else shop
            user.profile.save()
            users[username] = user
        wash = Service.objects.create(shop=shop, name='Wash Load', price=Decimal('60.00'))
        Service.objects.create(shop=shop, name='Dry Load', price=Decimal('50.00'))
        Service.objects.create(shop=shop, name='Detergent', price=Decimal('15.00'))
        for status in (Order.Status.RECEIVED, Order.Status.WASHING, Order.Status.READY):
            order = Order.objects.create(shop=shop, customer=users['demo_customer'],
                created_by=users['demo_staff'], status=status, total=Decimal('60.00'),
                cash_rendered=Decimal('100.00'), notes='Synthetic demonstration order')
            OrderItem.objects.create(order=order, service=wash, quantity=1, unit_price=wash.price)
        self.stdout.write(self.style.SUCCESS('Created four demo accounts, three services and three sample orders.'))
