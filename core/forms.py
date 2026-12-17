import re

from django import forms
from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError

from .models import User


# Registration form

USERNAME_RE = re.compile(r"^[A-Za-z0-9@.+_\-]+$")
USERNAME_HELP = "Use letters, numbers and @ . + - _ only (an email address works too)."


class RegistrationForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        error_messages={"required": "Enter a username."},
        widget=forms.TextInput(attrs={
            "placeholder": "e.g. sam or sam@example.com",
            "autocomplete": "username",
            "autocapitalize": "none",
        }),
    )

    password1 = forms.CharField(
        label="Password",
        strip=False,
        error_messages={"required": "Enter a password."},
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
        }),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        error_messages={"required": "Confirm your password."},
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
        }),
    )

    def clean_username(self):
        value = self.cleaned_data["username"].strip().lower()
        if not USERNAME_RE.match(value):
            raise ValidationError(USERNAME_HELP)
        return value

    def clean_password1(self):
        password = self.cleaned_data.get("password1")
        if password:
            password_validation.validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        return cleaned



# Profile form (edit username)

class ProfileForm(forms.Form):
    username = forms.CharField(max_length=150)

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        if not re.match(r"^[A-Za-z0-9\s'\-]+$", value):
            raise ValidationError(
                "Username may only contain letters, spaces, numbers, hyphens or apostrophes."
            )
        return value



# Change password form (while signed in; requires the current password)

class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    new_password1 = forms.CharField(
        label="New password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Min. 12 characters",
            "autocomplete": "new-password",
        }),
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Repeat new password",
            "autocomplete": "new-password",
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        current = self.cleaned_data["current_password"]
        if not self.user.check_password(current):
            raise ValidationError("Your current password is incorrect.")
        return current

    def clean_new_password1(self):
        password = self.cleaned_data.get("new_password1")
        if password:
            password_validation.validate_password(password, self.user)
        return password

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password1")
        p2 = cleaned.get("new_password2")
        if p1 and p2 and p1 != p2:
            self.add_error("new_password2", "Passwords do not match.")
        return cleaned




# Login form

class LoginForm(forms.Form):
    # Field is named "username" so django-axes can key lockouts on it.
    username = forms.CharField(
        max_length=150,
        error_messages={"required": "Enter your username."},
        widget=forms.TextInput(attrs={
            "autocomplete": "username",
            "autocapitalize": "none",
        }),
    )
    password = forms.CharField(
        strip=False,
        error_messages={"required": "Enter your password."},
        widget=forms.PasswordInput(attrs={
            "placeholder": "Enter password",
            "autocomplete": "current-password",
        }),
    )

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()



# Forgot password form

class ForgotPasswordForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            "placeholder": "your_username",
            "autocomplete": "username",
        }),
    )

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()



# Reset password form (new password)

class ResetPasswordForm(forms.Form):
    new_password1 = forms.CharField(
        label="New password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Min. 12 characters",
            "autocomplete": "new-password",
        }),
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Repeat new password",
            "autocomplete": "new-password",
        }),
    )

    def clean_new_password1(self):
        password = self.cleaned_data.get("new_password1")
        if password:
            password_validation.validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password1")
        p2 = cleaned.get("new_password2")
        if p1 and p2 and p1 != p2:
            self.add_error("new_password2", "Passwords do not match.")
        return cleaned


# Core Functionality Forms

class ListForm(forms.Form):
    name = forms.CharField(
        max_length=255,
        error_messages={"required": "List name cannot be empty."},
        widget=forms.TextInput(attrs={
            "placeholder": "List name",
        }),
    )

    def clean_name(self):
        value = self.cleaned_data["name"].strip()
        if not value:
            raise ValidationError("List name cannot be empty.")
        return value
    

class ItemForm(forms.Form):
    name = forms.CharField(
        max_length=255,
        error_messages={"required": "Item text cannot be empty."},
        widget=forms.TextInput(attrs={
            "placeholder": "Item name",
        }),
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "placeholder": "Item description (optional)",
            "rows": 3,
        }),
    )
    due_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={
            "type": "datetime-local",
        }),
    )

    def clean_name(self):
        value = self.cleaned_data["name"].strip()
        if not value:
            raise ValidationError("Item text cannot be empty.")
        return value

    def clean_description(self):
        value = self.cleaned_data.get("description", "").strip()
        return value
    
    

class EditItemForm(ItemForm):
    # Inherits from ItemForm
    pass

