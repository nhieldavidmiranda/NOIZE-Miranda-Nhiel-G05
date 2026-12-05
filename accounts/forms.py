import os
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from mutagen import File as MutagenFile

from .models import Category, Sound, UserProfile, UserSetting

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg"}
MAX_SOUND_SECONDS = 30
MAX_CUSTOM_SOUNDS = 50
MAX_AUDIO_BYTES = 10 * 1024 * 1024   # 10 MB
MAX_AVATAR_BYTES = 2 * 1024 * 1024   # 2 MB


class BootstrapMixin:
    """Adds the Bootstrap 'form-control' class to every field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class SignUpForm(BootstrapMixin, UserCreationForm):
    display_name = forms.CharField(max_length=50, label="Display name")
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "display_name", "password1", "password2")

    def clean_display_name(self):
        name = self.cleaned_data["display_name"].strip()
        if not name:
            raise forms.ValidationError("Display name cannot be empty.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.save()
        UserProfile.objects.create(
            user=user, display_name=self.cleaned_data["display_name"]
        )
        UserSetting.objects.create(user=user)
        return user


class LoginForm(BootstrapMixin, AuthenticationForm):
    """Login form with Bootstrap styling."""
    pass


class ProfileForm(BootstrapMixin, forms.ModelForm):
    """Edits the profile (display name, photo) and the user's email."""

    email = forms.EmailField(required=True)

    class Meta:
        model = UserProfile
        fields = ("display_name", "avatar_path")
        labels = {"avatar_path": "Profile photo (max 2 MB)"}

    field_order = ["display_name", "email", "avatar_path"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["email"].initial = user.email

    def clean_display_name(self):
        name = self.cleaned_data["display_name"].strip()
        if not name:
            raise forms.ValidationError("Display name cannot be empty.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        taken = User.objects.filter(email__iexact=email).exclude(pk=self.user.pk)
        if taken.exists():
            raise forms.ValidationError("This email is already used by another account.")
        return email

    def clean_avatar_path(self):
        avatar = self.cleaned_data.get("avatar_path")
        # Only check a newly uploaded file, not one that is already saved.
        if isinstance(avatar, UploadedFile) and avatar.size > MAX_AVATAR_BYTES:
            raise forms.ValidationError("The photo is too large. The maximum is 2 MB.")
        return avatar

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=commit)
        self.user.email = self.cleaned_data["email"]
        self.user.save()
        return profile


class CategoryForm(BootstrapMixin, forms.ModelForm):
    """Used by admins to add and edit categories."""

    class Meta:
        model = Category
        fields = ("name", "description")

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Category name cannot be empty.")
        duplicates = Category.objects.filter(name__iexact=name)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("A category with this name already exists.")
        return name


class SoundForm(BootstrapMixin, forms.ModelForm):
    """Add or edit a sound. Admins make built-in sounds; users make custom ones."""

    class Meta:
        model = Sound
        fields = ("title", "category", "file_path")
        labels = {
            "file_path": "Audio file (MP3, WAV, or OGG, max 30 seconds and 10 MB)"
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self._duration = None
        self.fields["category"].widget.attrs["class"] = "form-select"
        self.fields["file_path"].widget.attrs["accept"] = ".mp3,.wav,.ogg,audio/*"

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Title cannot be empty.")

        if self.instance.pk:
            owner = self.instance.uploaded_by
        else:
            owner = None if self.user.is_staff else self.user

        duplicates = Sound.objects.filter(title__iexact=title, uploaded_by=owner)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("You already have a sound with this title.")
        return title

    def clean_file_path(self):
        upload = self.cleaned_data.get("file_path")

        # Editing without choosing a new file: keep the existing one.
        if not isinstance(upload, UploadedFile):
            return upload

        extension = os.path.splitext(upload.name)[1].lower()
        if extension not in ALLOWED_AUDIO_EXTENSIONS:
            raise forms.ValidationError("Only MP3, WAV, or OGG files are allowed.")

        if upload.size > MAX_AUDIO_BYTES:
            raise forms.ValidationError("The file is too large. The maximum is 10 MB.")

        try:
            audio = MutagenFile(upload)
            length = audio.info.length if audio is not None and audio.info else None
        except Exception:
            length = None
        finally:
            upload.seek(0)

        if length is None:
            raise forms.ValidationError("This file could not be read as audio.")
        if length > MAX_SOUND_SECONDS:
            raise forms.ValidationError(
                f"This clip is {length:.1f} seconds long. The maximum is {MAX_SOUND_SECONDS} seconds."
            )

        rounded = round(length, 2)
        if rounded <= 0:
            raise forms.ValidationError("This clip is too short.")

        self._duration = Decimal(str(rounded))
        return upload

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not self.user.is_staff:
            count = Sound.objects.filter(uploaded_by=self.user).count()
            if count >= MAX_CUSTOM_SOUNDS:
                raise forms.ValidationError(
                    f"You can upload at most {MAX_CUSTOM_SOUNDS} custom sounds."
                )
        return cleaned

    def save(self, commit=True):
        sound = super().save(commit=False)
        if not sound.pk:
            sound.is_custom = not self.user.is_staff
            sound.uploaded_by = None if self.user.is_staff else self.user
        if self._duration is not None:
            sound.duration_seconds = self._duration
        if commit:
            sound.save()
        return sound

    

class PlaybackSettingsForm(BootstrapMixin, forms.ModelForm):
    """Lets a user choose the default volume and loop behaviour of the players."""

    class Meta:
        model = UserSetting
        fields = ("default_volume", "loop_playback")
        labels = {
            "default_volume": "Default volume (0 to 100)",
            "loop_playback": "Loop sounds when they finish",
        }
        widgets = {
            "default_volume": forms.NumberInput(attrs={"min": 0, "max": 100}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["loop_playback"].widget.attrs["class"] = "form-check-input"

    def clean_default_volume(self):
        volume = self.cleaned_data["default_volume"]
        if volume is None or not 0 <= volume <= 100:
            raise forms.ValidationError("Volume must be a number from 0 to 100.")
        return volume