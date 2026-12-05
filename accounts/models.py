from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class UserProfile(models.Model):
    profile_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(max_length=50)
    avatar_path = models.ImageField(upload_to="avatars/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_profile"

    def __str__(self):
        return self.display_name


class UserSetting(models.Model):
    THEME_CHOICES = [("light", "Light"), ("dark", "Dark")]

    setting_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="setting",
    )
    default_volume = models.SmallIntegerField(default=80)
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default="light")
    loop_playback = models.BooleanField(default=False)

    class Meta:
        db_table = "user_setting"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(default_volume__gte=0, default_volume__lte=100),
                name="chk_default_volume_range",
            ),
            models.CheckConstraint(
                condition=models.Q(theme__in=["light", "dark"]),
                name="chk_theme_values",
            ),
        ]

    def __str__(self):
        return f"Settings of {self.user}"


class Category(models.Model):
    category_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "category"
        verbose_name_plural = "categories"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="uq_category_name_ci"),
        ]

    def __str__(self):
        return self.name


class Sound(models.Model):
    sound_id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=100)
    file_path = models.FileField(upload_to="sounds/")
    duration_seconds = models.DecimalField(max_digits=5, decimal_places=2)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="sounds",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_sounds",
    )
    is_custom = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sound"
        ordering = ["title"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_seconds__gt=0, duration_seconds__lte=30),
                name="chk_sound_duration",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(is_custom=True, uploaded_by__isnull=False)
                    | models.Q(is_custom=False, uploaded_by__isnull=True)
                ),
                name="chk_sound_custom_has_owner",
            ),
            # A user cannot have two custom sounds with the same title (any letter case).
            models.UniqueConstraint(
                "uploaded_by",
                Lower("title"),
                name="uq_sound_owner_title_ci",
            ),
            # Built-in sounds (no owner) cannot share a title either.
            models.UniqueConstraint(
                Lower("title"),
                condition=models.Q(uploaded_by__isnull=True),
                name="uq_builtin_sound_title_ci",
            ),
        ]

    def __str__(self):
        return self.title


class Favorite(models.Model):
    favorite_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    sound = models.ForeignKey(
        Sound,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "favorite"
        ordering = ["-added_at"]
        constraints = [
            # BR-10: a user can favorite a given sound only once.
            models.UniqueConstraint(
                fields=["user", "sound"],
                name="uq_favorite_user_sound",
            ),
        ]

    def __str__(self):
        return f"{self.user} likes {self.sound}"