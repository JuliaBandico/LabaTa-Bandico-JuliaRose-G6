from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import Shop

from .models import Order, OrderItem, Service

User = get_user_model()


class OrderCoreFeatureTests(TestCase):
    def setUp(self):
        self.shop = Shop.objects.create(name="CleanSuds", is_active=True)
        self.other_shop = Shop.objects.create(name="OtherSuds", is_active=True)

        self.owner = User.objects.create_user("owner1", "owner1@example.com", "StrongPass123!")
        self.owner.profile.role = "shop_owner"
        self.owner.profile.shop = self.shop
        self.owner.profile.save()

        self.staff = User.objects.create_user("staff1", "staff1@example.com", "StrongPass123!")
        self.staff.profile.role = "counter_staff"
        self.staff.profile.shop = self.shop
        self.staff.profile.save()

        self.customer1 = User.objects.create_user("cust1", "cust1@example.com", "StrongPass123!")
        self.customer1.profile.role = "customer"
        self.customer1.profile.shop = self.shop
        self.customer1.profile.save()

        self.customer2 = User.objects.create_user("cust2", "cust2@example.com", "StrongPass123!")
        self.customer2.profile.role = "customer"
        self.customer2.profile.shop = self.shop
        self.customer2.profile.save()

        self.other_staff = User.objects.create_user("staff2", "staff2@example.com", "StrongPass123!")
        self.other_staff.profile.role = "counter_staff"
        self.other_staff.profile.shop = self.other_shop
        self.other_staff.profile.save()

        self.wash = Service.objects.create(shop=self.shop, name="Wash Load", price=Decimal("60.00"))
        self.detergent = Service.objects.create(shop=self.shop, name="Detergent", price=Decimal("10.00"))
        self.other_service = Service.objects.create(shop=self.other_shop, name="Wash Load", price=Decimal("70.00"))

        self.order1 = Order.objects.create(
            shop=self.shop,
            customer=self.customer1,
            created_by=self.staff,
            cash_rendered=Decimal("100.00"),
            total=Decimal("70.00"),
        )
        OrderItem.objects.create(order=self.order1, service=self.wash, quantity=1, unit_price=self.wash.price)
        OrderItem.objects.create(order=self.order1, service=self.detergent, quantity=1, unit_price=self.detergent.price)

    def _order_payload(self, customer_id, cash, items):
        data = {
            "customer": customer_id,
            "notes": "Fold neatly",
            "cash_rendered": str(cash),
            "items-TOTAL_FORMS": str(len(items)),
            "items-INITIAL_FORMS": "0",
            "items-MIN_NUM_FORMS": "0",
            "items-MAX_NUM_FORMS": "1000",
        }
        for idx, (svc_id, qty) in enumerate(items):
            data[f"items-{idx}-service"] = str(svc_id) if svc_id is not None else ""
            data[f"items-{idx}-quantity"] = str(qty) if qty is not None else ""
        return data

    def test_create_order_valid(self):
        self.client.force_login(self.staff)
        payload = self._order_payload(self.customer1.pk, "150.00", [(self.wash.pk, 2), (self.detergent.pk, 1)])
        resp = self.client.post(reverse("orders:create"), payload)
        created = Order.objects.exclude(pk=self.order1.pk).get()
        self.assertRedirects(resp, reverse("orders:detail", args=[created.pk]))
        self.assertEqual(created.total, Decimal("130.00"))
        self.assertEqual(created.change, Decimal("20.00"))
        self.assertEqual(created.items.count(), 2)

    def test_create_order_cash_short_rejected(self):
        self.client.force_login(self.staff)
        payload = self._order_payload(self.customer1.pk, "50.00", [(self.wash.pk, 2)])
        resp = self.client.post(reverse("orders:create"), payload)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("cash_rendered", resp.context["form"].errors)
        self.assertEqual(Order.objects.count(), 1)

    def test_create_order_duplicate_service_rejected(self):
        self.client.force_login(self.staff)
        payload = self._order_payload(self.customer1.pk, "200.00", [(self.wash.pk, 1), (self.wash.pk, 1)])
        resp = self.client.post(reverse("orders:create"), payload)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["formset"].non_form_errors())
        self.assertEqual(Order.objects.count(), 1)

    def test_create_order_invalid_quantity_rejected(self):
        self.client.force_login(self.staff)
        payload = self._order_payload(self.customer1.pk, "100.00", [(self.wash.pk, 0)])
        resp = self.client.post(reverse("orders:create"), payload)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("quantity", resp.context["formset"].forms[0].errors)
        self.assertEqual(Order.objects.count(), 1)

    def test_order_list_and_create_require_login(self):
        for url in [reverse("orders:list"), reverse("orders:create"), reverse("orders:detail", args=[self.order1.pk])]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse("login"), resp.url)

    def test_customer_cannot_view_other_customers_order(self):
        self.client.force_login(self.customer2)
        resp = self.client.get(reverse("orders:detail", args=[self.order1.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_staff_cannot_access_other_shops_order(self):
        self.client.force_login(self.other_staff)
        resp = self.client.get(reverse("orders:detail", args=[self.order1.pk]))
        self.assertEqual(resp.status_code, 404)
        edit_resp = self.client.post(reverse("orders:advance", args=[self.order1.pk]))
        self.assertEqual(edit_resp.status_code, 404)

    def test_role_checks_enforced_in_views(self):
        self.client.force_login(self.customer1)
        resp_create = self.client.get(reverse("orders:create"))
        self.assertRedirects(resp_create, reverse("manage:home"), fetch_redirect_response=False)

        resp_advance = self.client.post(reverse("orders:advance", args=[self.order1.pk]))
        self.assertRedirects(resp_advance, reverse("manage:home"), fetch_redirect_response=False)
        self.order1.refresh_from_db()
        self.assertEqual(self.order1.status, Order.Status.RECEIVED)

        self.client.force_login(self.staff)
        resp_delete = self.client.post(reverse("orders:delete", args=[self.order1.pk]))
        self.assertRedirects(resp_delete, reverse("manage:home"), fetch_redirect_response=False)
        self.assertTrue(Order.objects.filter(pk=self.order1.pk).exists())

    def test_stage_advance_and_cancel_reject_get_requests(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("orders:advance", args=[self.order1.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("orders:cancel", args=[self.order1.pk])).status_code, 405)
        self.order1.refresh_from_db()
        self.assertEqual(self.order1.status, Order.Status.RECEIVED)

    def test_non_received_order_cannot_be_edited_or_cancelled(self):
        self.client.force_login(self.staff)
        adv = self.client.post(reverse("orders:advance", args=[self.order1.pk]))
        self.assertRedirects(adv, reverse("orders:detail", args=[self.order1.pk]))
        self.order1.refresh_from_db()
        self.assertEqual(self.order1.status, Order.Status.WASHING)

        edit_resp = self.client.get(reverse("orders:update", args=[self.order1.pk]))
        self.assertRedirects(edit_resp, reverse("orders:detail", args=[self.order1.pk]))

        cancel_resp = self.client.post(reverse("orders:cancel", args=[self.order1.pk]))
        self.assertRedirects(cancel_resp, reverse("orders:detail", args=[self.order1.pk]))
        self.order1.refresh_from_db()
        self.assertEqual(self.order1.status, Order.Status.WASHING)

    def test_owner_delete_requires_confirmation_then_deletes(self):
        self.client.force_login(self.owner)
        confirm_page = self.client.get(reverse("orders:delete", args=[self.order1.pk]))
        self.assertEqual(confirm_page.status_code, 200)
        self.assertContains(confirm_page, "Delete order")
        self.assertTrue(Order.objects.filter(pk=self.order1.pk).exists())

        post_del = self.client.post(reverse("orders:delete", args=[self.order1.pk]))
        self.assertRedirects(post_del, reverse("orders:list"))
        self.assertFalse(Order.objects.filter(pk=self.order1.pk).exists())

    def test_owner_service_create_and_invalid_price_rejected(self):
        self.client.force_login(self.owner)
        add_resp = self.client.post(
            reverse("orders:services"),
            {"action": "add", "name": "Bleach", "price": "15.00"},
        )
        self.assertRedirects(add_resp, reverse("orders:services"))
        bleach = Service.objects.get(shop=self.shop, name="Bleach")

        bad_price = self.client.post(
            reverse("orders:services"),
            {"action": "price", "id": str(bleach.pk), "price": "-5.00"},
        )
        self.assertEqual(bad_price.status_code, 200)
        bleach.refresh_from_db()
        self.assertEqual(bleach.price, Decimal("15.00"))

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
    def test_invalid_order_id_returns_custom_404(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse("orders:detail", args=[999999]))
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Page Not Found", status_code=404)

    def test_csrf_protection_enforced_on_order_post(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.staff)
        resp = csrf_client.post(reverse("orders:advance", args=[self.order1.pk]))
        self.assertEqual(resp.status_code, 403)
