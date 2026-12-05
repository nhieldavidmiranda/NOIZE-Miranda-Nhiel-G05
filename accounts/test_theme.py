from django.contrib.auth.models import User
from django.urls import reverse

from .factories import PASSWORD, MediaTestCase, make_user
from .models import UserSetting


class ThemeToggleTests(MediaTestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.url = reverse("theme_toggle")

    def theme_of(self, user):
        return UserSetting.objects.get(user=user).theme

    def test_toggle_requires_login(self):
        response = self.client.post(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_toggle_does_not_accept_get_requests(self):
        self.client.login(username="alice", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(self.theme_of(self.alice), "light")

    def test_toggle_switches_light_to_dark_and_back(self):
        self.client.login(username="alice", password=PASSWORD)
        self.client.post(self.url)
        self.assertEqual(self.theme_of(self.alice), "dark")
        self.client.post(self.url)
        self.assertEqual(self.theme_of(self.alice), "light")

    def test_toggle_only_changes_the_logged_in_users_setting(self):
        self.client.login(username="alice", password=PASSWORD)
        self.client.post(self.url)
        self.assertEqual(self.theme_of(self.bob), "light")

    def test_toggle_creates_settings_for_a_user_who_has_none(self):
        User.objects.create_user(username="carol", password=PASSWORD)
        self.client.login(username="carol", password=PASSWORD)
        self.client.post(self.url)
        self.assertEqual(UserSetting.objects.get(user__username="carol").theme, "dark")

    def test_toggle_returns_to_the_page_the_user_came_from(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(self.url, {"next": "/sounds/?q=dog"})
        self.assertRedirects(response, "/sounds/?q=dog", fetch_redirect_response=False)

    def test_toggle_ignores_a_redirect_to_another_website(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(self.url, {"next": "https://evil.example.com/"})
        self.assertRedirects(response, reverse("home"))


class ThemeRenderingTests(MediaTestCase):
    def setUp(self):
        self.alice = make_user("alice")

    def test_visitor_page_defaults_to_light(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'data-bs-theme="light"')
        self.assertContains(response, 'id="theme-toggle"')

    def test_user_with_dark_setting_gets_dark_pages(self):
        UserSetting.objects.filter(user=self.alice).update(theme="dark")
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.get(reverse("sound_list"))
        self.assertContains(response, 'data-bs-theme="dark"')
        self.assertContains(response, reverse("theme_toggle"))

    def test_user_with_light_setting_gets_light_pages(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.get(reverse("sound_list"))
        self.assertContains(response, 'data-bs-theme="light"')

    def test_user_without_settings_record_still_gets_a_page(self):
        User.objects.create_user(username="carol", password=PASSWORD)
        self.client.login(username="carol", password=PASSWORD)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-bs-theme="light"')