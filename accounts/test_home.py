from django.urls import reverse

from .factories import PASSWORD, MediaTestCase, make_sound, make_user
from .models import Category


class HomePageTests(MediaTestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Memes")
        self.alice = make_user("alice")

    def test_visitor_sees_landing_page_with_signup_and_login(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/home.html")
        self.assertContains(response, "Get started")
        self.assertContains(response, reverse("signup"))
        self.assertContains(response, reverse("login"))
        self.assertNotContains(response, "Open sound library")

    def test_logged_in_user_sees_library_and_dashboard_links(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome back")
        self.assertContains(response, "Open sound library")
        self.assertContains(response, reverse("dashboard"))
        self.assertNotContains(response, "Get started")

    def test_counts_include_only_built_in_sounds_and_all_categories(self):
        Category.objects.create(name="Animals")
        make_sound("Beep", self.category)
        make_sound("Gong", self.category)
        make_sound("My clip", self.category, owner=self.alice)  # custom: not counted
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["sound_count"], 2)
        self.assertEqual(response.context["category_count"], 2)

    def test_counts_are_zero_when_library_is_empty(self):
        Category.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["sound_count"], 0)
        self.assertEqual(response.context["category_count"], 0)


class NavbarTests(MediaTestCase):
    def setUp(self):
        self.alice = make_user("alice")

    def test_logo_links_to_landing_page(self):
        response = self.client.get(reverse("login"))
        self.assertContains(response, f'href="{reverse("home")}"')

    def test_logged_in_navbar_has_library_and_favorites_links(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{reverse("sound_list")}">Library')
        self.assertContains(response, f'href="{reverse("favorite_list")}">Favorites')

    def test_visitor_navbar_hides_library_and_favorites_links(self):
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, f'href="{reverse("favorite_list")}">Favorites')
        self.assertNotContains(response, f'href="{reverse("sound_list")}">Library')