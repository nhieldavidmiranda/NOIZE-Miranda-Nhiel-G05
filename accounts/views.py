from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import (
    CategoryForm,
    LoginForm,
    PlaybackSettingsForm,
    ProfileForm,
    SignUpForm,
    SoundForm,
)
from .models import Category, Favorite, Sound, UserProfile, UserSetting


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Account created successfully! You can now log in.")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)


class DashboardRedirectView(LoginRequiredMixin, View):
    """Sends each logged-in user to the dashboard for their role."""

    def get(self, request):
        if request.user.is_staff:
            return redirect("admin_dashboard")
        return redirect("user_dashboard")


class AdminDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = "accounts/admin_dashboard.html"

    def test_func(self):
        return self.request.user.is_staff


class UserDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = "accounts/user_dashboard.html"

    def test_func(self):
        return not self.request.user.is_staff


class ProfileView(LoginRequiredMixin, UpdateView):
    """Lets a logged-in user view and edit ONLY their own profile."""

    form_class = ProfileForm
    template_name = "accounts/profile.html"
    success_url = reverse_lazy("profile")

    def get_object(self, queryset=None):
        user = self.request.user
        profile, _ = UserProfile.objects.get_or_create(
            user=user, defaults={"display_name": user.username}
        )
        UserSetting.objects.get_or_create(user=user)
        return profile

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)


# ---------- Categories (admin only) ----------

class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only logged-in admins (is_staff) may use the view."""

    def test_func(self):
        return self.request.user.is_staff


class CategoryListView(AdminRequiredMixin, ListView):
    model = Category
    template_name = "accounts/category_list.html"
    context_object_name = "categories"


class CategoryCreateView(AdminRequiredMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "accounts/category_form.html"
    success_url = reverse_lazy("category_list")

    def form_valid(self, form):
        messages.success(self.request, "Category added successfully.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)


class CategoryUpdateView(AdminRequiredMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "accounts/category_form.html"
    success_url = reverse_lazy("category_list")

    def form_valid(self, form):
        messages.success(self.request, "Category updated successfully.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)


class CategoryDeleteView(AdminRequiredMixin, DeleteView):
    model = Category
    template_name = "accounts/category_confirm_delete.html"
    success_url = reverse_lazy("category_list")

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "This category still has sounds, so it cannot be deleted.",
            )
            return redirect("category_list")
        messages.success(self.request, "Category deleted.")
        return response


# ---------- Sounds ----------

MAX_SEARCH_LENGTH = 100


def can_modify_sound(user, sound):
    """BR-09: only the owner may change a custom sound; only admins change built-in ones."""
    if sound.is_custom:
        return sound.uploaded_by_id == user.pk
    return user.is_staff


def visible_sounds(user):
    """Admins see every sound. Users see built-in sounds plus their own."""
    sounds = Sound.objects.select_related("category", "uploaded_by")
    if not user.is_staff:
        sounds = sounds.filter(Q(is_custom=False) | Q(uploaded_by=user))
    return sounds


class SoundListView(LoginRequiredMixin, ListView):
    """The sound library.

    Supports ?category=<id> and ?q=<text> (matches the title or the category name).
    """

    template_name = "accounts/sound_list.html"
    context_object_name = "sounds"

    def get_search_query(self):
        return self.request.GET.get("q", "").strip()[:MAX_SEARCH_LENGTH]

    def get_queryset(self):
        sounds = visible_sounds(self.request.user)

        category_id = self.request.GET.get("category")
        if category_id and category_id.isdigit():
            sounds = sounds.filter(category_id=int(category_id))

        search = self.get_search_query()
        if search:
            sounds = sounds.filter(
                Q(title__icontains=search) | Q(category__name__icontains=search)
            )
        return sounds

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        favorite_ids = set(
            Favorite.objects.filter(user=self.request.user).values_list(
                "sound_id", flat=True
            )
        )
        sounds = list(context["sounds"])
        for sound in sounds:
            sound.can_modify = can_modify_sound(self.request.user, sound)
            sound.is_favorite = sound.pk in favorite_ids
        context["sounds"] = sounds
        context["categories"] = Category.objects.all()
        context["selected_category"] = self.request.GET.get("category", "")
        context["search_query"] = self.get_search_query()
        return context


class SoundCreateView(LoginRequiredMixin, CreateView):
    model = Sound
    form_class = SoundForm
    template_name = "accounts/sound_form.html"
    success_url = reverse_lazy("sound_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Sound added successfully.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)


class SoundOwnerMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Blocks anyone who is not allowed to change this particular sound."""

    def test_func(self):
        return can_modify_sound(self.request.user, self.get_object())


class SoundUpdateView(SoundOwnerMixin, UpdateView):
    model = Sound
    form_class = SoundForm
    template_name = "accounts/sound_form.html"
    success_url = reverse_lazy("sound_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Sound updated successfully.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)


class SoundDeleteView(SoundOwnerMixin, DeleteView):
    model = Sound
    template_name = "accounts/sound_confirm_delete.html"
    success_url = reverse_lazy("sound_list")

    def form_valid(self, form):
        audio_file = self.object.file_path
        response = super().form_valid(form)
        audio_file.delete(save=False)  # also remove the file from media storage
        messages.success(self.request, "Sound deleted.")
        return response


# ---------- Favorites ----------

class FavoriteToggleView(LoginRequiredMixin, View):
    """POST only: adds the sound to the user's favorites, or removes it if already there."""

    http_method_names = ["post"]

    def post(self, request, pk):
        # Only sounds this user is allowed to see can be favorited.
        sound = get_object_or_404(visible_sounds(request.user), pk=pk)

        favorite, created = Favorite.objects.get_or_create(user=request.user, sound=sound)
        if created:
            messages.success(request, f"Added \"{sound.title}\" to your favorites.")
        else:
            favorite.delete()
            messages.info(request, f"Removed \"{sound.title}\" from your favorites.")

        next_url = request.POST.get("next", "")
        if not url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            next_url = reverse("sound_list")
        return redirect(next_url)


class FavoriteListView(LoginRequiredMixin, ListView):
    """Shows only the logged-in user's own favorites."""

    template_name = "accounts/favorite_list.html"
    context_object_name = "favorites"

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related(
            "sound__category", "sound__uploaded_by"
        )


# ---------- Login / logout with messages ----------

class MessageLoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Welcome back, {form.get_user().username}!")
        return response


class MessageLogoutView(auth_views.LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "You have been logged out.")
        return response


# ---------- Landing page ----------

class HomeView(TemplateView):
    """Public welcome page. Works for visitors and for logged-in users."""

    template_name = "accounts/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sound_count"] = Sound.objects.filter(is_custom=False).count()
        context["category_count"] = Category.objects.count()
        return context


# ---------- Theme ----------

class ThemeToggleView(LoginRequiredMixin, View):
    """POST only: switches the logged-in user's saved theme between light and dark."""

    http_method_names = ["post"]

    def post(self, request):
        setting, _ = UserSetting.objects.get_or_create(user=request.user)
        setting.theme = "dark" if setting.theme == "light" else "light"
        setting.save(update_fields=["theme"])

        next_url = request.POST.get("next", "")
        if not url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            next_url = reverse("home")
        return redirect(next_url)
    

# ---------- Playback settings ----------

class PlaybackSettingsView(LoginRequiredMixin, UpdateView):
    """Lets a logged-in user edit ONLY their own playback settings."""

    form_class = PlaybackSettingsForm
    template_name = "accounts/settings.html"
    success_url = reverse_lazy("playback_settings")

    def get_object(self, queryset=None):
        setting, _ = UserSetting.objects.get_or_create(user=self.request.user)
        return setting

    def form_valid(self, form):
        messages.success(self.request, "Settings saved.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below and try again.")
        return super().form_invalid(form)