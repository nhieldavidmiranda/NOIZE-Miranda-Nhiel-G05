from .models import UserSetting


def theme(request):
    """Makes the logged-in user's saved settings available to every template."""
    chosen = "light"
    volume = 80
    loop = False

    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        saved = (
            UserSetting.objects.filter(user=user)
            .values("theme", "default_volume", "loop_playback")
            .first()
        )
        if saved:
            if saved["theme"] in ("light", "dark"):
                chosen = saved["theme"]
            volume = saved["default_volume"]
            loop = saved["loop_playback"]

    return {"theme": chosen, "default_volume": volume, "loop_playback": loop}