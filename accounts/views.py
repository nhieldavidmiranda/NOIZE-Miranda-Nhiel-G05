from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import CategoryForm, ProfileForm, SignUpForm
from .models import Category, UserProfile, UserSetting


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