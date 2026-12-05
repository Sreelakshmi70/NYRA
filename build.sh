#!/usr/bin/env bash
# Exit on error
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate

# Optionally bootstrap admin user from environment variables and seed catalog data
python manage.py shell -c "
import os
from products.models import Product
from django.contrib.auth.models import User
from django.core.management import call_command

admin_username = os.environ.get('ADMIN_USERNAME', '').strip()
admin_password = os.environ.get('ADMIN_PASSWORD', '').strip()
admin_email = os.environ.get('ADMIN_EMAIL', '').strip()

if admin_username and admin_password:
    admin_u, created = User.objects.get_or_create(
        username=admin_username,
        defaults={
            'email': admin_email,
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
        }
    )
    if created or not admin_u.check_password(admin_password):
        admin_u.set_password(admin_password)
    if admin_email and admin_u.email != admin_email:
        admin_u.email = admin_email
    admin_u.is_staff = True
    admin_u.is_superuser = True
    admin_u.is_active = True
    admin_u.save()

if not Product.objects.exists():
    call_command('loaddata', 'initial_products.json')
"
