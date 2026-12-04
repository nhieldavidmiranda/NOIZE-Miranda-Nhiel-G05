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