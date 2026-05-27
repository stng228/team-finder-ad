from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import User
from .utils import validate_phone, validate_github_url


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Пароль")

    class Meta:
        model = User
        fields = ("name", "surname", "email")

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email"
        self.fields["username"].widget.attrs.update({"placeholder": "Email"})
        self.fields["password"].widget.attrs.update({"placeholder": "Пароль"})

    @property
    def email(self):
        return self["username"]


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")

    def clean_phone(self):
        phone = self.cleaned_data.get("phone")
        return validate_phone(phone, instance=self.instance)

    def clean_github_url(self):
        url = self.cleaned_data.get("github_url")
        return validate_github_url(url)
