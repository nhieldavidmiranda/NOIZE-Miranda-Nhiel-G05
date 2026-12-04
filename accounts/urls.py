from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import LoginForm
from .views import (
    AdminDashboardView,
    DashboardRedirectView,
    ProfileView,
    SignUpView,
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
]