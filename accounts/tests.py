import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Shop

User = get_user_model()


def _make_test_image(filename="avatar.png"):
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), color="blue").save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(filename, buf.read(), content_type="image/png")


class StandardFeaturesTests(TestCase):
    def setUp(self):
        self.shop = Shop.objects.create(name="FreshWash", is_active=True)
        self.admin = User.objects.create_user("sysadmin", "admin@example.com", "StrongPass123!")
        self.admin.profile.role = "admin"
        self.admin.profile.save()

        self.owner = User.objects.create_user("owner1", "owner1@example.com", "StrongPass123!")
        self.owner.profile.role = "shop_owner"
        self.owner.profile.shop = self.shop
        self.owner.profile.save()

        self.staff = User.objects.create_user("staff1", "staff1@example.com", "StrongPass123!")
        self.staff.profile.role = "counter_staff"
        self.staff.profile.shop = self.shop
        self.staff.profile.save()

        self.customer = User.objects.create_user("cust1", "cust1@example.com", "StrongPass123!")
        self.customer.profile.role = "customer"
        self.customer.profile.shop = self.shop
        self.customer.profile.save()

    def test_customer_registration_valid_and_duplicate_blocked(self):
        resp = self.client.post(
            reverse("register"),
            {
                "username": "newcust",
                "email": "newcust@example.com",
                "first_name": "New",
                "last_name": "Customer",
                "password": "StrongPass123!",
                "password_confirm": "StrongPass123!",
                "shop": self.shop.pk,
            },
        )
        self.assertRedirects(resp, reverse("login"))
        user = User.objects.get(username="newcust")
        self.assertEqual(user.profile.role, "customer")
        self.assertEqual(user.profile.shop, self.shop)

        dup = self.client.post(
            reverse("register"),
            {
                "username": "NEWCUST",
                "email": "other@example.com",
                "password": "StrongPass123!",
                "password_confirm": "StrongPass123!",
                "shop": self.shop.pk,
            },
        )
        self.assertEqual(dup.status_code, 200)
        self.assertFormError(dup.context["form"], "username", "That username is already taken.")

    def test_login_with_email_and_logout_post(self):
        resp = self.client.post(
            reverse("login"),
            {"username": "cust1@example.com", "password": "StrongPass123!"},
        )
        self.assertRedirects(resp, reverse("dashboard_redirect"), fetch_redirect_response=False)

        logout_resp = self.client.post(reverse("logout"))
        self.assertRedirects(logout_resp, reverse("login"), fetch_redirect_response=False)

    def test_role_based_dashboards_render_without_template_errors(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("manage:shop_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("manage:shop_create")).status_code, 200)

        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("manage:owner_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("manage:staff_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("manage:staff_create")).status_code, 200)
        self.assertEqual(self.client.get(reverse("manage:customer_list")).status_code, 200)

        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(reverse("customer_dashboard")).status_code, 200)
        denied = self.client.get(reverse("manage:owner_dashboard"))
        self.assertRedirects(denied, reverse("manage:home"), fetch_redirect_response=False)

    def test_profile_update_and_photo_upload_validation(self):
        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                self.client.force_login(self.customer)
                photo = _make_test_image()
                resp = self.client.post(
                    reverse("profile"),
                    {
                        "first_name": "Julia",
                        "last_name": "Bandico",
                        "email": "cust1@example.com",
                        "contact_number": "09171234567",
                        "profile_photo": photo,
                    },
                )
                self.assertRedirects(resp, reverse("profile"))
                self.customer.refresh_from_db()
                self.assertTrue(bool(self.customer.profile.profile_photo))
                page = self.client.get(reverse("profile"))
                self.assertContains(page, self.customer.profile.profile_photo.url)

                bad_file = SimpleUploadedFile("script.txt", b"not-an-image", content_type="text/plain")
                bad_resp = self.client.post(
                    reverse("profile"),
                    {
                        "first_name": "Julia",
                        "last_name": "Bandico",
                        "email": "cust1@example.com",
                        "contact_number": "abc",
                        "profile_photo": bad_file,
                    },
                )
                self.assertEqual(bad_resp.status_code, 200)
                self.assertTrue(bad_resp.context["profile_form"].errors)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
    def test_custom_404_page_rendered_when_debug_false(self):
        self.client.force_login(self.customer)
        resp = self.client.get("/nonexistent-page-check/")
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Page Not Found", status_code=404)


class ProductionMediaTests(TestCase):
    @override_settings(STORAGES={
        'default': {'BACKEND': 'accounts.storage.DatabaseMediaStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    })
    def test_photo_persists_and_is_private(self):
        from .models import StoredMedia
        shop = Shop.objects.create(name='Media Test')
        user = User.objects.create_user('photo_user', password='test-only-secret')
        user.profile.shop = shop
        user.profile.save()
        other = User.objects.create_user('other_user', password='test-only-secret')
        other.profile.shop = shop
        other.profile.save()
        self.client.force_login(user)
        response = self.client.post(reverse('profile'), {
            'first_name': 'Demo', 'last_name': 'User', 'email': 'photo@example.test',
            'contact_number': '', 'profile_photo': _make_test_image(),
        })
        self.assertRedirects(response, reverse('profile'))
        user.refresh_from_db()
        name = user.profile.profile_photo.name
        url = user.profile.profile_photo.url
        self.assertTrue(StoredMedia.objects.filter(pk=name).exists())
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
