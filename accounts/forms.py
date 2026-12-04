from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import Category, UserProfile, UserSetting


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
        labels = {"avatar_path": "Profile photo"}

    field_order = ["display_name", "email", "avatar_path"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["email"].initial = user.email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        taken = User.objects.filter(email__iexact=email).exclude(pk=self.user.pk)
        if taken.exists():
            raise forms.ValidationError("This email is already used by another account.")
        return email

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