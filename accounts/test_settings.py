from django.contrib.auth.models import User
from django.urls import reverse

from .factories import PASSWORD, MediaTestCase, make_sound, make_user
from .models import Category, UserSetting


class PlaybackSettingsTests(MediaTestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.url = reverse("playback_settings")

    def setting_of(self, user):
        return UserSetting.objects.get(user=user)

    def test_settings_page_requires_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_settings_page_shows_current_values(self):
        UserSetting.objects.filter(user=self.alice).update(default_volume=35)
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].initial["default_volume"], 35)

    def test_valid_settings_are_saved(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(
            self.url, {"default_volume": 40, "loop_playback": "on"}
        )
        self.assertRedirects(response, self.url)
        setting = self.setting_of(self.alice)
        self.assertEqual(setting.default_volume, 40)
        self.assertTrue(setting.loop_playback)

    def test_unchecked_loop_is_saved_as_off(self):
        UserSetting.objects.filter(user=self.alice).update(loop_playback=True)
        self.client.login(username="alice", password=PASSWORD)
        self.client.post(self.url, {"default_volume": 80})
        self.assertFalse(self.setting_of(self.alice).loop_playback)

    def test_volume_above_100_is_rejected(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(self.url, {"default_volume": 101})
        self.assertEqual(response.status_code, 200)
        self.assertIn("default_volume", response.context["form"].errors)
        self.assertEqual(self.setting_of(self.alice).default_volume, 80)

    def test_negative_volume_is_rejected(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(self.url, {"default_volume": -5})
        self.assertEqual(response.status_code, 200)
        self.assertIn("default_volume", response.context["form"].errors)
        self.assertEqual(self.setting_of(self.alice).default_volume, 80)

    def test_non_number_volume_is_rejected(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(self.url, {"default_volume": "loud"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("default_volume", response.context["form"].errors)

    def test_empty_volume_is_rejected(self):
        self.client.login(username="alice", password=PASSWORD)
        response = self.client.post(self.url, {"default_volume": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("default_volume", response.context["form"].errors)

    def test_user_only_changes_their_own_settings(self):
        self.client.login(username="alice", password=PASSWORD)
        self.client.post(self.url, {"default_volume": 10, "loop_playback": "on"})
        bob = self.setting_of(self.bob)
        self.assertEqual(bob.default_volume, 80)
        self.assertFalse(bob.loop_playback)

    def test_user_without_settings_record_can_save_settings(self):
        User.objects.create_user(username="carol", password=PASSWORD)
        self.client.login(username="carol", password=PASSWORD)
        self.client.post(self.url, {"default_volume": 55})
        self.assertEqual(
            UserSetting.objects.get(user__username="carol").default_volume, 55
        )


class PlayerUsesSettingsTests(MediaTestCase):
    def setUp(self):
        self.alice = make_user("alice")
        category = Category.objects.create(name="Memes")
        make_sound("Beep", category)
        self.client.login(username="alice", password=PASSWORD)

    def test_library_page_carries_the_users_volume_and_loop(self):
        UserSetting.objects.filter(user=self.alice).update(
            default_volume=35, loop_playback=True
        )
        response = self.client.get(reverse("sound_list"))
        self.assertContains(response, "audio.volume = 35 / 100")
        self.assertContains(response, "audio.loop = true")

    def test_default_settings_are_80_percent_and_no_loop(self):
        response = self.client.get(reverse("sound_list"))
        self.assertContains(response, "audio.volume = 80 / 100")
        self.assertContains(response, "audio.loop = false")

    def test_zero_volume_is_kept_as_zero(self):
        UserSetting.objects.filter(user=self.alice).update(default_volume=0)
        response = self.client.get(reverse("sound_list"))
        self.assertContains(response, "audio.volume = 0 / 100")

    def test_navbar_has_a_settings_link_for_logged_in_users(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{reverse("playback_settings")}">Settings')