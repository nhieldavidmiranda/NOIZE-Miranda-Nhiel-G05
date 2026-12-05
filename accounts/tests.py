from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .factories import PASSWORD, make_user
from .models import UserProfile, UserSetting


class RegistrationTests(TestCase):
    def setUp(self):
        make_user("alice")

    def signup_data(self, **overrides):
        data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "display_name": "New User",
            "password1": "Zebra-Quartz-4821",
            "password2": "Zebra-Quartz-4821",
        }
        data.update(overrides)
        return data

    def test_valid_signup_creates_user_profile_and_settings(self):
        response = self.client.post(reverse("signup"), self.signup_data())
        self.assertRedirects(response, reverse("login"))
        user = User.objects.get(username="newuser")
        self.assertTrue(
            UserProfile.objects.filter(user=user, display_name="New User").exists()
        )
        self.assertTrue(UserSetting.objects.filter(user=user).exists())

    def test_password_is_stored_hashed(self):
        self.client.post(reverse("signup"), self.signup_data())
        user = User.objects.get(username="newuser")
        self.assertNotEqual(user.password, "Zebra-Quartz-4821")
        self.assertTrue(user.check_password("Zebra-Quartz-4821"))

    def test_duplicate_email_is_rejected(self):
        response = self.client.post(
            reverse("signup"), self.signup_data(email="ALICE@example.com")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newuser").exists())
        self.assertFormError(
            response.context["form"],
            "email",
            "An account with this email already exists.",
        )

    def test_mismatched_passwords_are_rejected(self):
        response = self.client.post(
            reverse("signup"), self.signup_data(password2="Different-Pass-9999")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newuser").exists())


class LoginLogoutTests(TestCase):
    def setUp(self):
        make_user("alice")
        make_user("boss", staff=True)

    def test_wrong_password_shows_error_and_does_not_log_in(self):
        response = self.client.post(
            reverse("login"), {"username": "alice", "password": "wrong-password"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter a correct username and password")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_sends_user_to_the_user_dashboard(self):
        response = self.client.post(
            reverse("login"), {"username": "alice", "password": PASSWORD}
        )
        self.assertRedirects(
            response, reverse("dashboard"), fetch_redirect_response=False
        )
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("user_dashboard"))

    def test_login_sends_admin_to_the_admin_dashboard(self):
        self.client.login(username="boss", password=PASSWORD)
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("admin_dashboard"))

    def test_logout_works_with_post_only(self):
        self.client.login(username="alice", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class RoleAndProfileTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        make_user("boss", staff=True)

    def test_protected_pages_require_login(self):
        for name in ["dashboard", "admin_dashboard", "user_dashboard", "profile"]:
            with self.subTest(page=name):
                url = reverse(name)
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_user_cannot_open_admin_dashboard(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_open_user_dashboard(self):
        self.client.login(username="boss", password=PASSWORD)
        response = self.client.get(reverse("user_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_user_edits_only_their_own_profile(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(
            reverse("profile"),
            {"display_name": "Alice Cooper", "email": "alice@example.com"},
        )
        self.assertRedirects(response, reverse("profile"))
        self.assertEqual(
            UserProfile.objects.get(user=self.alice).display_name, "Alice Cooper"
        )
        self.assertEqual(UserProfile.objects.get(user=self.bob).display_name, "bob")

    def test_blank_display_name_is_rejected(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(
            reverse("profile"), {"display_name": "   ", "email": "alice@example.com"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("display_name", response.context["form"].errors)
        self.assertEqual(UserProfile.objects.get(user=self.alice).display_name, "alice")