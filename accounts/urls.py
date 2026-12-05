from django.urls import path

from .views import (
    AdminDashboardView,
    CategoryCreateView,
    CategoryDeleteView,
    CategoryListView,
    CategoryUpdateView,
    DashboardRedirectView,
    FavoriteListView,
    FavoriteToggleView,
    HomeView,
    MessageLoginView,
    MessageLogoutView,
    PlaybackSettingsView,
    ProfileView,
    SignUpView,
    SoundCreateView,
    SoundDeleteView,
    SoundListView,
    SoundUpdateView,
    ThemeToggleView,
    UserDashboardView,
)

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("signup/", SignUpView.as_view(), name="signup"),
    path("login/", MessageLoginView.as_view(), name="login"),
    path("logout/", MessageLogoutView.as_view(), name="logout"),
    path("dashboard/", DashboardRedirectView.as_view(), name="dashboard"),
    path("dashboard/admin/", AdminDashboardView.as_view(), name="admin_dashboard"),
    path("dashboard/user/", UserDashboardView.as_view(), name="user_dashboard"),
    path("profile/", ProfileView.as_view(), name="profile"),

    # Categories (admin only)
    path("categories/", CategoryListView.as_view(), name="category_list"),
    path("categories/add/", CategoryCreateView.as_view(), name="category_add"),
    path("categories/<int:pk>/edit/", CategoryUpdateView.as_view(), name="category_edit"),
    path("categories/<int:pk>/delete/", CategoryDeleteView.as_view(), name="category_delete"),

    # Sounds
    path("sounds/", SoundListView.as_view(), name="sound_list"),
    path("sounds/add/", SoundCreateView.as_view(), name="sound_add"),
    path("sounds/<int:pk>/edit/", SoundUpdateView.as_view(), name="sound_edit"),
    path("sounds/<int:pk>/delete/", SoundDeleteView.as_view(), name="sound_delete"),

    # Favorites
    path("favorites/", FavoriteListView.as_view(), name="favorite_list"),
    path("sounds/<int:pk>/favorite/", FavoriteToggleView.as_view(), name="favorite_toggle"),

    # Theme and playback settings
    path("theme/toggle/", ThemeToggleView.as_view(), name="theme_toggle"),
    path("settings/", PlaybackSettingsView.as_view(), name="playback_settings"),
]