from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.urls import reverse

from .factories import PASSWORD, MediaTestCase, make_sound, make_user, make_wav
from .models import Category, Favorite, Sound


class SoundCreateTests(MediaTestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Memes")
        self.alice = make_user("alice")
        self.client.login(username="alice", password=PASSWORD)

    def upload(self, title="Boom", content=None, name="boom.wav"):
        audio = SimpleUploadedFile(name, content or make_wav(1.0))
        return self.client.post(
            reverse("sound_add"),
            {"title": title, "category": self.category.pk, "file_path": audio},
        )

    def test_valid_upload_creates_custom_sound_owned_by_user(self):
        response = self.upload()
        self.assertRedirects(response, reverse("sound_list"))
        sound = Sound.objects.get(title="Boom")
        self.assertTrue(sound.is_custom)
        self.assertEqual(sound.uploaded_by, self.alice)
        self.assertEqual(sound.duration_seconds, Decimal("1.00"))

    def test_file_with_wrong_extension_is_rejected(self):
        response = self.upload(content=b"just some text", name="note.txt")
        self.assertEqual(response.status_code, 200)
        self.assertIn("file_path", response.context["form"].errors)
        self.assertEqual(Sound.objects.count(), 0)

    def test_clip_longer_than_30_seconds_is_rejected(self):
        response = self.upload(content=make_wav(31, rate=1000), name="long.wav")
        self.assertEqual(response.status_code, 200)
        self.assertIn("30 seconds", response.context["form"].errors["file_path"][0])
        self.assertEqual(Sound.objects.count(), 0)

    def test_file_over_10_mb_is_rejected(self):
        response = self.upload(content=b"\x00" * (10 * 1024 * 1024 + 1), name="big.wav")
        self.assertEqual(response.status_code, 200)
        self.assertIn("too large", response.context["form"].errors["file_path"][0])
        self.assertEqual(Sound.objects.count(), 0)

    def test_duplicate_title_is_rejected_in_any_letter_case(self):
        self.upload(title="Boom")
        response = self.upload(title="boom")
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.assertEqual(Sound.objects.count(), 1)

    def test_empty_form_shows_required_errors(self):
        response = self.client.post(reverse("sound_add"), {})
        self.assertEqual(response.status_code, 200)
        for field in ["title", "category", "file_path"]:
            self.assertIn(field, response.context["form"].errors)
        self.assertEqual(Sound.objects.count(), 0)


class SoundAccessTests(MediaTestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Memes")
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.boss = make_user("boss", staff=True)
        self.builtin = make_sound("Builtin", self.category)
        self.alice_sound = make_sound("Alice Sound", self.category, owner=self.alice)

    def login(self, username):
        self.client.login(username=username, password=PASSWORD)

    def test_sound_pages_require_login(self):
        pages = [
            reverse("sound_list"),
            reverse("sound_add"),
            reverse("sound_edit", kwargs={"pk": self.alice_sound.pk}),
            reverse("sound_delete", kwargs={"pk": self.alice_sound.pk}),
        ]
        for url in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_user_sees_builtin_and_own_sounds_but_not_others(self):
        make_sound("Bob Sound", self.category, owner=self.bob)
        self.login("alice")
        response = self.client.get(reverse("sound_list"))
        titles = [sound.title for sound in response.context["sounds"]]
        self.assertIn("Builtin", titles)
        self.assertIn("Alice Sound", titles)
        self.assertNotIn("Bob Sound", titles)

    def test_user_cannot_edit_another_users_sound(self):
        self.login("bob")
        url = reverse("sound_edit", kwargs={"pk": self.alice_sound.pk})
        self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(
            url, {"title": "Hacked", "category": self.category.pk}
        )
        self.assertEqual(response.status_code, 403)
        self.alice_sound.refresh_from_db()
        self.assertEqual(self.alice_sound.title, "Alice Sound")

    def test_user_cannot_delete_another_users_sound(self):
        self.login("bob")
        url = reverse("sound_delete", kwargs={"pk": self.alice_sound.pk})
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertTrue(Sound.objects.filter(pk=self.alice_sound.pk).exists())

    def test_user_cannot_edit_or_delete_builtin_sound(self):
        self.login("alice")
        edit_url = reverse("sound_edit", kwargs={"pk": self.builtin.pk})
        delete_url = reverse("sound_delete", kwargs={"pk": self.builtin.pk})
        self.assertEqual(self.client.get(edit_url).status_code, 403)
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.assertTrue(Sound.objects.filter(pk=self.builtin.pk).exists())

    def test_owner_can_edit_own_sound(self):
        self.login("alice")
        url = reverse("sound_edit", kwargs={"pk": self.alice_sound.pk})
        response = self.client.post(
            url, {"title": "Renamed", "category": self.category.pk}
        )
        self.assertRedirects(response, reverse("sound_list"))
        self.alice_sound.refresh_from_db()
        self.assertEqual(self.alice_sound.title, "Renamed")

    def test_owner_can_delete_own_sound(self):
        self.login("alice")
        url = reverse("sound_delete", kwargs={"pk": self.alice_sound.pk})
        response = self.client.post(url)
        self.assertRedirects(response, reverse("sound_list"))
        self.assertFalse(Sound.objects.filter(pk=self.alice_sound.pk).exists())

    def test_opening_delete_page_only_asks_for_confirmation(self):
        self.login("alice")
        url = reverse("sound_delete", kwargs={"pk": self.alice_sound.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Sound.objects.filter(pk=self.alice_sound.pk).exists())

    def test_admin_cannot_edit_a_users_custom_sound(self):
        self.login("boss")
        url = reverse("sound_edit", kwargs={"pk": self.alice_sound.pk})
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_can_edit_builtin_sound(self):
        self.login("boss")
        url = reverse("sound_edit", kwargs={"pk": self.builtin.pk})
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_unknown_sound_id_returns_404(self):
        self.login("alice")
        url = reverse("sound_edit", kwargs={"pk": 999999})
        self.assertEqual(self.client.get(url).status_code, 404)


class CategoryTests(MediaTestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.boss = make_user("boss", staff=True)
        self.category = Category.objects.create(name="Memes")

    def login(self, username):
        self.client.login(username=username, password=PASSWORD)

    def test_category_pages_require_login(self):
        for name in ["category_list", "category_add"]:
            with self.subTest(page=name):
                url = reverse(name)
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_regular_user_is_blocked_from_category_pages(self):
        self.login("alice")
        pk = {"pk": self.category.pk}
        pages = [
            reverse("category_list"),
            reverse("category_add"),
            reverse("category_edit", kwargs=pk),
            reverse("category_delete", kwargs=pk),
        ]
        for url in pages:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(reverse("category_add"), {"name": "Sneaky"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Category.objects.filter(name="Sneaky").exists())

    def test_admin_can_add_a_category(self):
        self.login("boss")
        response = self.client.post(
            reverse("category_add"), {"name": "Animals", "description": "Animal sounds"}
        )
        self.assertRedirects(response, reverse("category_list"))
        self.assertTrue(Category.objects.filter(name="Animals").exists())

    def test_duplicate_category_name_is_rejected_in_any_letter_case(self):
        self.login("boss")
        response = self.client.post(reverse("category_add"), {"name": "memes"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Category.objects.count(), 1)

    def test_blank_category_name_is_rejected(self):
        self.login("boss")
        response = self.client.post(reverse("category_add"), {"name": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Category.objects.count(), 1)

    def test_category_that_still_has_sounds_cannot_be_deleted(self):
        make_sound("Boom", self.category)
        self.login("boss")
        url = reverse("category_delete", kwargs={"pk": self.category.pk})
        response = self.client.post(url, follow=True)
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
        shown = [str(message) for message in response.context["messages"]]
        self.assertIn("This category still has sounds, so it cannot be deleted.", shown)

    def test_empty_category_can_be_deleted(self):
        self.login("boss")
        url = reverse("category_delete", kwargs={"pk": self.category.pk})
        response = self.client.post(url)
        self.assertRedirects(response, reverse("category_list"))
        self.assertFalse(Category.objects.filter(pk=self.category.pk).exists())
        

class SoundSearchTests(MediaTestCase):
    def setUp(self):
        self.animals = Category.objects.create(name="Animals")
        self.music = Category.objects.create(name="Music")
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        make_sound("Dog Bark", self.animals)
        make_sound("Cat Meow", self.animals)
        make_sound("Gong", self.music)
        make_sound("Bob Dog Secret", self.animals, owner=self.bob)
        self.client.login(username="alice", password=PASSWORD)

    def titles(self, **params):
        response = self.client.get(reverse("sound_list"), params)
        self.assertEqual(response.status_code, 200)
        return sorted(sound.title for sound in response.context["sounds"])

    def test_search_finds_sound_by_title(self):
        self.assertEqual(self.titles(q="dog"), ["Dog Bark"])

    def test_search_ignores_letter_case(self):
        self.assertEqual(self.titles(q="DOG"), ["Dog Bark"])

    def test_search_matches_category_name(self):
        self.assertEqual(self.titles(q="anim"), ["Cat Meow", "Dog Bark"])

    def test_search_with_no_match_returns_nothing(self):
        self.assertEqual(self.titles(q="zzzz"), [])

    def test_search_combines_with_category_filter(self):
        self.assertEqual(self.titles(q="dog", category=self.music.pk), [])
        self.assertEqual(self.titles(q="dog", category=self.animals.pk), ["Dog Bark"])

    def test_search_never_shows_another_users_sound(self):
        self.assertNotIn("Bob Dog Secret", self.titles(q="dog"))

    def test_blank_search_shows_everything_allowed(self):
        self.assertEqual(self.titles(q="   "), ["Cat Meow", "Dog Bark", "Gong"])

    def test_special_characters_and_long_text_do_not_crash(self):
        for text in ["%", "_", "'", '"; DROP TABLE sound;--', "<script>x</script>", "a" * 500]:
            with self.subTest(text=text[:20]):
                self.titles(q=text)

    def test_search_requires_login(self):
        self.client.logout()
        url = reverse("sound_list")
        response = self.client.get(url, {"q": "dog"})
        self.assertRedirects(response, f"{reverse('login')}?next={url}%3Fq%3Ddog")
        

class FavoriteTests(MediaTestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Memes")
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.builtin = make_sound("Builtin", self.category)
        self.other_builtin = make_sound("Other", self.category)
        self.bob_sound = make_sound("Bob Sound", self.category, owner=self.bob)
        self.client.login(username="alice", password=PASSWORD)

    def toggle(self, sound, **data):
        url = reverse("favorite_toggle", kwargs={"pk": sound.pk})
        return self.client.post(url, data)

    def test_first_click_adds_a_favorite(self):
        response = self.toggle(self.builtin)
        self.assertRedirects(response, reverse("sound_list"))
        self.assertTrue(
            Favorite.objects.filter(user=self.alice, sound=self.builtin).exists()
        )

    def test_second_click_removes_the_favorite(self):
        self.toggle(self.builtin)
        self.toggle(self.builtin)
        self.assertFalse(
            Favorite.objects.filter(user=self.alice, sound=self.builtin).exists()
        )

    def test_database_blocks_a_duplicate_favorite(self):
        Favorite.objects.create(user=self.alice, sound=self.builtin)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favorite.objects.create(user=self.alice, sound=self.builtin)
        self.assertEqual(Favorite.objects.count(), 1)

    def test_user_can_favorite_their_own_custom_sound(self):
        mine = make_sound("Mine", self.category, owner=self.alice)
        self.toggle(mine)
        self.assertTrue(Favorite.objects.filter(user=self.alice, sound=mine).exists())

    def test_toggle_does_not_accept_get_requests(self):
        url = reverse("favorite_toggle", kwargs={"pk": self.builtin.pk})
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(Favorite.objects.count(), 0)

    def test_toggle_requires_login(self):
        self.client.logout()
        url = reverse("favorite_toggle", kwargs={"pk": self.builtin.pk})
        response = self.client.post(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")
        self.assertEqual(Favorite.objects.count(), 0)

    def test_cannot_favorite_another_users_custom_sound(self):
        response = self.toggle(self.bob_sound)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Favorite.objects.count(), 0)

    def test_unknown_sound_id_returns_404(self):
        url = reverse("favorite_toggle", kwargs={"pk": 999999})
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_favorites_page_requires_login(self):
        self.client.logout()
        url = reverse("favorite_list")
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_favorites_page_shows_only_my_own_favorites(self):
        Favorite.objects.create(user=self.alice, sound=self.builtin)
        Favorite.objects.create(user=self.bob, sound=self.bob_sound)
        Favorite.objects.create(user=self.bob, sound=self.other_builtin)
        response = self.client.get(reverse("favorite_list"))
        self.assertEqual(response.status_code, 200)
        titles = [favorite.sound.title for favorite in response.context["favorites"]]
        self.assertEqual(titles, ["Builtin"])

    def test_toggle_returns_to_the_page_the_user_came_from(self):
        response = self.toggle(self.builtin, next="/sounds/?q=bui")
        self.assertRedirects(response, "/sounds/?q=bui", fetch_redirect_response=False)

    def test_toggle_ignores_a_redirect_to_another_website(self):
        response = self.toggle(self.builtin, next="https://evil.example.com/")
        self.assertRedirects(response, reverse("sound_list"))

    def test_library_marks_which_sounds_are_favorites(self):
        Favorite.objects.create(user=self.alice, sound=self.builtin)
        response = self.client.get(reverse("sound_list"))
        flags = {sound.title: sound.is_favorite for sound in response.context["sounds"]}
        self.assertEqual(flags, {"Builtin": True, "Other": False})

    def test_deleting_a_sound_removes_its_favorites(self):
        Favorite.objects.create(user=self.alice, sound=self.builtin)
        self.builtin.delete()
        self.assertEqual(Favorite.objects.count(), 0)