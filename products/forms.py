
import re
from django import forms
from .models import Product, ProductSize, ProductColor, Order, Category, StoreSetting, ProductReview


class StoreSettingForm(forms.ModelForm):
    class Meta:
        model = StoreSetting
        fields = [
            'store_name', 'logo', 'phone', 'whatsapp', 'upi_id', 'email', 'address', 'announcement',
            'delivery_charge', 'free_delivery_above', 'gst_percentage',
            'bank_account_name', 'bank_name', 'bank_account_number', 'bank_ifsc', 'bank_branch',
            'whatsapp_auto_notifications', 'whatsapp_api_provider', 'whatsapp_phone_number_id',
            'whatsapp_access_token', 'whatsapp_instance_id',
            # Brand Story Banner (User Dashboard)
            'story_show', 'story_tag', 'story_title', 'story_description',
            'story_stat1_value', 'story_stat1_label', 'story_stat2_value', 'story_stat2_label',
            'story_badge_title', 'story_badge_subtitle',
            # Footer Customization & Social Media
            'footer_about', 'instagram_url', 'facebook_url', 'youtube_url', 'twitter_url', 'pinterest_url', 'footer_copyright_text'
        ]
        widgets = {
            'store_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'NYRA'}),
            'logo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98470 12345'}),
            'whatsapp': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98470 12345'}),
            'upi_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 9847012345@okaxis or nyra@upi'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'support@nyra.com'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Kochi, Kerala, India - 682001'}),
            'announcement': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Top announcement text'}),
            'delivery_charge': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '50.00'}),
            'free_delivery_above': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '999.00'}),
            'gst_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '5.00'}),
            'bank_account_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. NYRA BOUTIQUE'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. State Bank of India / HDFC Bank'}),
            'bank_account_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 12345678901234'}),
            'bank_ifsc': forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': 'e.g. SBIN0001234'}),
            'bank_branch': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. M.G. Road, Kochi'}),
            'whatsapp_auto_notifications': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'whatsapp_api_provider': forms.Select(attrs={'class': 'form-select'}),
            'whatsapp_phone_number_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 104829104928104 (Meta Phone Number ID)'}),
            'whatsapp_access_token': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'EAAB... (Meta Permanent Access Token)'}),
            'whatsapp_instance_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. instance12345 (UltraMsg)'}),
            # Brand Story Banner
            'story_show': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'story_tag': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. The NYRA Promise'}),
            'story_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Pure Luxury Weaves, Designed for Everyday Splendor'}),
            'story_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe your brand promise and collections...'}),
            'story_stat1_value': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10k+'}),
            'story_stat1_label': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Happy Customers'}),
            'story_stat2_value': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '100%'}),
            'story_stat2_label': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Pure Fabrics'}),
            'story_badge_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Authentic Indian Collections'}),
            'story_badge_subtitle': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Chanderi • Mulmul • Pure Cotton • Silk Blends'}),
            # Footer Customization
            'footer_about': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Short boutique description shown in footer'}),
            'instagram_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://instagram.com/yourhandle'}),
            'facebook_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://facebook.com/yourpage'}),
            'youtube_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://youtube.com/@yourchannel'}),
            'twitter_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://x.com/yourhandle'}),
            'pinterest_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://pinterest.com/yourprofile'}),
            'footer_copyright_text': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'All rights reserved.'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter category name (e.g. Sarees)'})
        }


ProductSizeFormSet = forms.inlineformset_factory(
    Product,
    ProductSize,
    fields=['size', 'stock'],
    extra=6,
    can_delete=True,
    widgets={
        'size': forms.Select(attrs={'class': 'form-select form-select-sm'}),
        'stock': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'min': '0'}),
    },
)

ProductColorFormSet = forms.inlineformset_factory(
    Product,
    ProductColor,
    fields=['name', 'color_code', 'image'],
    extra=4,
    can_delete=True,
    widgets={
        'name': forms.TextInput(attrs={
            'class': 'form-control form-control-sm color-name-input',
            'placeholder': 'e.g. Wine Red',
            'list': 'fashionColorsList',
            'autocomplete': 'off'
        }),
        'color_code': forms.TextInput(attrs={
            'class': 'form-control form-control-sm color-hex-input font-monospace text-uppercase',
            'placeholder': '#0f3834',
            'maxlength': '7'
        }),
        'image': forms.ClearableFileInput(attrs={'class': 'form-control form-control-sm'}),
    },
)


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name',
            'sku',
            'category',
            'price',
            'mrp',
            'stock',
            'image',
            'description',
            'status',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter product name'
            }),
            'sku': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. TSHIRT-001'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0.01',
                'step': '0.01',
                'placeholder': 'e.g. 1499.00'
            }),
            'mrp': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0.01',
                'step': '0.01',
                'placeholder': 'e.g. 1999.00 (Optional)'
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4
            }),
            'status': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price <= 0:
            raise forms.ValidationError('Price must be greater than zero.')
        return price

    def clean_mrp(self):
        mrp = self.cleaned_data.get('mrp')
        if mrp is not None and mrp <= 0:
            raise forms.ValidationError('MRP must be greater than zero.')
        return mrp

    def clean(self):
        cleaned_data = super().clean()
        price = cleaned_data.get('price')
        mrp = cleaned_data.get('mrp')
        if price and mrp and mrp < price:
            self.add_error('mrp', 'Original MRP should be greater than or equal to the selling price.')
        return cleaned_data


class DeliveryForm(forms.ModelForm):
    """Cart checkout: delivery details."""

    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "city", "pincode"]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "10 digit mobile number"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "House, street, area"}),
            "city": forms.TextInput(attrs={"class": "form-control", "placeholder": "City"}),
            "pincode": forms.TextInput(attrs={"class": "form-control", "placeholder": "6 digit pincode"}),
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"[6-9]\d{9}", phone):
            raise forms.ValidationError("Enter a valid 10 digit mobile number.")
        return phone

    def clean_pincode(self):
        pincode = self.cleaned_data["pincode"].strip()
        if not re.fullmatch(r"\d{6}", pincode):
            raise forms.ValidationError("Pincode must be 6 digits.")
        return pincode


class OrderForm(DeliveryForm):
    """Buy Now: delivery details + quantity."""

    class Meta(DeliveryForm.Meta):
        fields = DeliveryForm.Meta.fields + ["quantity"]
        widgets = {
            **DeliveryForm.Meta.widgets,
            "quantity": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
        }

    def __init__(self, *args, product=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.product = product
        if product:
            self.fields["quantity"].widget.attrs["max"] = product.stock

    def clean_quantity(self):
        qty = self.cleaned_data["quantity"]
        if qty < 1:
            raise forms.ValidationError("Quantity must be at least 1.")
        if self.product and qty > self.product.stock:
            raise forms.ValidationError(f"Only {self.product.stock} left in stock.")
        return qty


class ProductReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ['rating', 'title', 'comment', 'image', 'image2']
        widgets = {
            'rating': forms.HiddenInput(attrs={'id': 'id_rating', 'value': '5'}),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Review Headline (e.g., Perfect fit, stunning color & fast delivery!)'
            }),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Share your honest feedback on fabric quality, fitting, packaging, and real feel...'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'id': 'reviewImage1'
            }),
            'image2': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'id': 'reviewImage2'
            }),
        }


class AdminProductReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ['product', 'user', 'rating', 'title', 'comment', 'image', 'image2', 'is_verified_purchase']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select'}),
            'user': forms.Select(attrs={'class': 'form-select'}),
            'rating': forms.Select(
                choices=[
                    (5, '5 ★★★★★ — Excellent'),
                    (4, '4 ★★★★☆ — Very Good'),
                    (3, '3 ★★★☆☆ — Good'),
                    (2, '2 ★★☆☆☆ — Fair'),
                    (1, '1 ★☆☆☆☆ — Poor'),
                ],
                attrs={'class': 'form-select'}
            ),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Review headline (e.g. Stunning fabric & perfect fitting!)'
            }),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter detailed customer review text...'
            }),
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'image2': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'is_verified_purchase': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

