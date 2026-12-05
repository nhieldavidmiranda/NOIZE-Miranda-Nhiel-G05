import io
import shutil
import tempfile
import wave
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from .models import Sound, UserProfile, UserSetting

PASSWORD = "Pass12345!"


class MediaTestCase(TestCase):
    """A TestCase that saves uploaded files in a temporary folder, not in media/."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        media_dir = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=media_dir)
        override.enable()
        cls.addClassCleanup(shutil.rmtree, media_dir, True)
        cls.addClassCleanup(override.disable)


def make_user(username, staff=False):
    """Creates a user together with the profile and settings records."""
    user = User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password=PASSWORD,
        is_staff=staff,
    )
    UserProfile.objects.create(user=user, display_name=username)
    UserSetting.objects.create(user=user)
    return user


def make_wav(seconds=1.0, rate=8000):
    """Returns the bytes of a silent WAV file that is `seconds` long."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"\x00\x00" * int(rate * seconds))
    return buffer.getvalue()


def make_sound(title, category, owner=None):
    """Creates a sound. No owner means built-in; an owner means custom."""
    sound = Sound(
        title=title,
        category=category,
        duration_seconds=Decimal("1.00"),
        uploaded_by=owner,
        is_custom=owner is not None,
    )
    sound.file_path.save(f"{title}.wav", ContentFile(make_wav()), save=False)
    sound.save()
    return sound