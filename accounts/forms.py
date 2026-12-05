from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

class RegisterForm(UserCreationForm):
    username = forms.CharField(
        label="Username",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter username',
            'autocomplete': 'username',
            'autofocus': True,
        }),
        help_text=""
    )
    email = forms.EmailField(
        label="Email",
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email',
            'autocomplete': 'email',
        }),
        help_text=""
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
            field.help_text = ''

        if 'password1' in self.fields:
            self.fields['password1'].label = 'Password'
            self.fields['password1'].widget.attrs['placeholder'] = 'Enter password'
            self.fields['password1'].help_text = ''
        if 'password2' in self.fields:
            self.fields['password2'].label = 'Password confirmation'
            self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'
            self.fields['password2'].help_text = ''

    def clean_username(self):
        # Allow spaces, numbers, alphanumeric characters freely
        username = self.cleaned_data.get('username', '').strip()
        if not username:
            raise ValidationError("This field is required.")

        # Check unique username
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("A user with that username already exists.")

        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if email and User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean_password2(self):
        p1 = self.cleaned_data.get('password1')
        p2 = self.cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise ValidationError("Passwords do not match.")
        return p2

    def _post_clean(self):
        super()._post_clean()
        if 'username' in self.errors:
            # Filter out default UnicodeUsernameValidator error to allow whitespace, symbols, etc.
            filtered_errors = [err for err in self.errors['username'] if 'Enter a valid username' not in str(err)]
            if filtered_errors:
                self.errors['username'] = filtered_errors
            else:
                del self.errors['username']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user
