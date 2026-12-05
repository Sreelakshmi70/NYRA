
import re
import os
import json
import urllib.request
import urllib.error
import threading
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.conf import settings
from .forms import RegisterForm
import secrets
import time
from django.core.cache import cache
from django.contrib.auth import get_user_model

def get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '127.0.0.1')
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from .models import PasswordOTP

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Automatically log in new customer immediately
            login(request, user)
            display_name = user.first_name or user.username
            messages.success(request, f"Welcome to NYRA, {display_name}!")
            return redirect('dashboard')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})



def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    ip = get_client_ip(request)
    lockout_key = f"login_lock_{ip}"
    attempts_key = f"login_att_{ip}"

    # Check if IP is currently locked out
    lockout_until = cache.get(lockout_key)
    if lockout_until:
        remaining = int(lockout_until - time.time())
        if remaining > 0:
            minutes = max(1, (remaining + 59) // 60)
            messages.error(request, f"Security Lock: Too many failed login attempts. Please try again in {minutes} minute(s).")
            return render(request, 'accounts/login.html')
        else:
            cache.delete(lockout_key)
            cache.delete(attempts_key)

    if request.method == 'POST':
        identifier = (request.POST.get('email') or request.POST.get('username') or '').strip()
        password = request.POST.get('password', '')

        if not identifier or not password:
            messages.error(request, 'Please enter your email address and password.')
        else:
            user = None
            candidate_usernames = [identifier]

            # 1. Email match (case-insensitive)
            match_email = User.objects.filter(email__iexact=identifier).first()
            if match_email:
                candidate_usernames.insert(0, match_email.username)
            else:
                # 2. Case-insensitive username match (for staff / existing accounts)
                match_user = User.objects.filter(username__iexact=identifier).first()
                if match_user:
                    candidate_usernames.insert(0, match_user.username)

                # 3. Sanitized name match
                clean_id = re.sub(r'[^a-zA-Z0-9.@+_-]+', '_', identifier).strip('_')
                if clean_id and clean_id != identifier:
                    match_clean = User.objects.filter(username__iexact=clean_id).first()
                    if match_clean:
                        candidate_usernames.insert(0, match_clean.username)

                # 4. First name match
                match_first = User.objects.filter(first_name__iexact=identifier).first()
                if match_first:
                    candidate_usernames.insert(0, match_first.username)

            for u_name in candidate_usernames:
                user = authenticate(request, username=u_name, password=password)
                if user is not None:
                    break

            if user is not None:
                # Clear failed attempts on successful login
                cache.delete(attempts_key)
                cache.delete(lockout_key)
                login(request, user)
                next_url = request.GET.get('next') or request.POST.get('next')
                if next_url:
                    return redirect(next_url)
                display_name = user.first_name or user.username
                messages.success(request, f"Welcome back, {display_name}!")
                return redirect('dashboard')
            else:
                attempts = cache.get(attempts_key, 0) + 1
                cache.set(attempts_key, attempts, timeout=900)  # 15 minutes window

                if attempts >= 5:
                    cache.set(lockout_key, time.time() + 900, timeout=900)
                    messages.error(request, "Security alert: 5 consecutive failed login attempts. This connection is temporarily locked for 15 minutes.")
                else:
                    remaining_attempts = 5 - attempts
                    messages.error(request, f"Invalid email address or password. ({remaining_attempts} attempt{'s' if remaining_attempts > 1 else ''} remaining before security lock)")

    return render(request, 'accounts/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been signed out of NYRA.')
    return redirect('home')




User = get_user_model()

MAX_ATTEMPTS = 5


def _send_otp_email_async(subject, message, from_email, recipient_email, username, otp):
    # 1. Try Brevo HTTPS API (Port 443 - never blocked on Render)
    brevo_api_key = os.environ.get('BREVO_API_KEY', '').strip()
    if brevo_api_key:
        try:
            sender_email = from_email or os.environ.get('EMAIL_HOST_USER') or 'noreply@nyra.com'
            payload = {
                'sender': {'name': 'NYRA', 'email': sender_email},
                'to': [{'email': recipient_email, 'name': username}],
                'subject': subject,
                'htmlContent': f"""
                <div style="font-family: Arial, sans-serif; max-width: 500px; margin: auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 12px; background: #faf6ec;">
                    <div style="text-align: center; margin-bottom: 20px;">
                        <h2 style="color: #0f3834; margin: 0; font-family: Georgia, serif; letter-spacing: 2px;">NYRA</h2>
                        <p style="color: #c59b58; margin: 4px 0 0; font-size: 13px;">Wear with your vibe</p>
                    </div>
                    <div style="background: #ffffff; padding: 24px; border-radius: 8px;">
                        <p style="font-size: 15px; color: #333;">Hello <strong>{username}</strong>,</p>
                        <p style="font-size: 14px; color: #555;">Your One-Time Password (OTP) for resetting your NYRA account password is:</p>
                        <div style="text-align: center; margin: 24px 0;">
                            <span style="display: inline-block; font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #0f3834; background: #f0f7f5; padding: 12px 24px; border-radius: 8px; border: 2px dashed #c59b58;">{otp}</span>
                        </div>
                        <p style="font-size: 13px; color: #777;">This code is valid for 10 minutes. Please do not share this OTP with anyone.</p>
                    </div>
                    <p style="text-align: center; font-size: 12px; color: #888; margin-top: 20px;">Team NYRA — Boutique Fashion</p>
                </div>
                """
            }
            req = urllib.request.Request(
                'https://api.brevo.com/v3/smtp/email',
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'api-key': brevo_api_key,
                    'Content-Type': 'application/json',
                    'Accept': 'application/json'
                }
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status in (200, 201, 202):
                    print(f"[OTP Email] Sent successfully via Brevo HTTPS API to {recipient_email}")
                    return
        except Exception as e:
            print(f"[OTP Brevo Error] Failed: {e}")

    # 2. Try Resend HTTPS API (Port 443 - never blocked on Render)
    resend_api_key = os.environ.get('RESEND_API_KEY', '').strip()
    if resend_api_key:
        try:
            sender = from_email or 'NYRA <onboarding@resend.dev>'
            payload = {
                'from': sender,
                'to': [recipient_email],
                'subject': subject,
                'html': f"""
                <div style="font-family: Arial, sans-serif; max-width: 500px; margin: auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 12px; background: #faf6ec;">
                    <div style="text-align: center; margin-bottom: 20px;">
                        <h2 style="color: #0f3834; margin: 0; font-family: Georgia, serif; letter-spacing: 2px;">NYRA</h2>
                        <p style="color: #c59b58; margin: 4px 0 0; font-size: 13px;">Wear with your vibe</p>
                    </div>
                    <div style="background: #ffffff; padding: 24px; border-radius: 8px;">
                        <p style="font-size: 15px; color: #333;">Hello <strong>{username}</strong>,</p>
                        <p style="font-size: 14px; color: #555;">Your One-Time Password (OTP) for resetting your NYRA account password is:</p>
                        <div style="text-align: center; margin: 24px 0;">
                            <span style="display: inline-block; font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #0f3834; background: #f0f7f5; padding: 12px 24px; border-radius: 8px; border: 2px dashed #c59b58;">{otp}</span>
                        </div>
                        <p style="font-size: 13px; color: #777;">This code is valid for 10 minutes. Please do not share this OTP with anyone.</p>
                    </div>
                    <p style="text-align: center; font-size: 12px; color: #888; margin-top: 20px;">Team NYRA — Boutique Fashion</p>
                </div>
                """
            }
            req = urllib.request.Request(
                'https://api.resend.com/emails',
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'Authorization': f'Bearer {resend_api_key}',
                    'Content-Type': 'application/json'
                }
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status in (200, 201, 202):
                    print(f"[OTP Email] Sent successfully via Resend HTTPS API to {recipient_email}")
                    return
        except Exception as e:
            print(f"[OTP Resend Error] Failed: {e}")

    # 3. Standard SMTP fallback
    try:
        send_mail(
            subject,
            message,
            from_email,
            [recipient_email],
            fail_silently=False,
        )
        print(f"[OTP Email] Sent successfully via SMTP to {recipient_email}")
    except Exception as e:
        print(f"[OTP SMTP Error] Failed: {e}")


def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        if not email:
            messages.error(request, 'Please enter your registered email address.')
            return render(request, 'accounts/forgot_password.html')

        user = User.objects.filter(email__iexact=email).first()

        if not user:
            messages.error(request, f'No registered NYRA account found with email "{email}". Please check your email or register for an account.')
            return render(request, 'accounts/forgot_password.html')

        otp = str(secrets.randbelow(900000) + 100000)  # 6 digits
        PasswordOTP.objects.filter(user=user).delete()
        PasswordOTP.objects.create(user=user, otp_hash=make_password(otp))

        subject = 'NYRA - Your Password Reset OTP'
        body = (
            f"Hello {user.first_name or user.username},\n\n"
            f"Your One-Time Password (OTP) for resetting your NYRA account password is: {otp}\n\n"
            f"This code is valid for 10 minutes. Please do not share this OTP with anyone.\n\n"
            f"If you did not request this code, please ignore this email.\n\n"
            f"Warm regards,\n"
            f"Team NYRA"
        )
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', None)

        # Dispatch in background thread for instantaneous page load (Zero Lag)
        threading.Thread(
            target=_send_otp_email_async,
            args=(subject, body, from_email, user.email, user.username, otp),
            daemon=True
        ).start()

        messages.success(request, f'A 6-digit OTP has been sent to your email address ({user.email}). Please check your inbox.')
        request.session['reset_email'] = user.email
        return redirect('verify_otp')

    return render(request, 'accounts/forgot_password.html')


def verify_otp(request):
    email = request.session.get('reset_email')
    if not email:
        messages.error(request, 'Please enter your email first.')
        return redirect('forgot_password')

    if request.method == 'POST':
        otp = request.POST.get('otp', '').strip()
        p1 = request.POST.get('password1', '')
        p2 = request.POST.get('password2', '')

        user = User.objects.filter(email__iexact=email).first()
        record = PasswordOTP.objects.filter(user=user).first() if user else None

        # No OTP / expired / too many attempts -> start again
        if not record or record.is_expired() or record.attempts >= MAX_ATTEMPTS:
            messages.error(request, 'This OTP is invalid or has expired. Please request a new one.')
            return redirect('forgot_password')

        # 1. Check password rules first (does not use up an OTP attempt)
        form_errors = []
        if not p1 or not p2:
            form_errors.append('Please enter and confirm your new password.')
        elif p1 != p2:
            form_errors.append('The two passwords do not match.')

        if form_errors:
            for err in form_errors:
                messages.error(request, err)
            return render(request, 'accounts/verify_otp.html', {'email': email})

        # 2. Check the OTP
        if not check_password(otp, record.otp_hash):
            record.attempts += 1
            record.save()
            left = MAX_ATTEMPTS - record.attempts
            if left > 0:
                messages.error(request, f'Incorrect OTP. You have {left} attempt{"s" if left != 1 else ""} left.')
                return render(request, 'accounts/verify_otp.html', {'email': email})
            messages.error(request, 'Too many incorrect attempts. Please request a new OTP.')
            return redirect('forgot_password')

        # 3. All good
        user.set_password(p1)
        user.save()
        record.delete()
        request.session.pop('reset_email', None)
        messages.success(request, 'Your password has been changed successfully. Please log in with your new password.')
        return redirect('login')

    return render(request, 'accounts/verify_otp.html', {'email': email})