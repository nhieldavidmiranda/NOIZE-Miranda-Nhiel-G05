from .models import UserSetting


def theme(request):
    """Makes the logged-in user's saved theme available to every template."""
    chosen = "light"
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        saved = (
            UserSetting.objects.filter(user=user)
            .values_list("theme", flat=True)
            .first()
        )
        if saved in ("light", "dark"):
            chosen = saved
    return {"theme": chosen}