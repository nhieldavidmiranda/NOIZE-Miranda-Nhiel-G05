from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import LoginForm
from .views import (
    AdminDashboardView,
    CategoryCreateView,
    CategoryDeleteView,
    CategoryListView,
    CategoryUpdateView,
    DashboardRedirectView,
    ProfileView,
    SignUpView,
    SoundCreateView,
    SoundDeleteView,
    SoundListView,
    SoundUpdateView,
    UserDashboardView,
)

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html",
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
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
]