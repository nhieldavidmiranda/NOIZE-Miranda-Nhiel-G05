from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import UserProfile, UserSetting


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