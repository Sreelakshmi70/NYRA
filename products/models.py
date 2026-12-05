from django.db import models
from django.conf import settings

# Create your models here.

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True)
    category = models.ForeignKey(Category,on_delete=models.PROTECT,related_name="products")
    price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Selling price")
    mrp = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Original MRP shown as strike-through")
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    description = models.TextField(blank=True)
    status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    class Meta:
        ordering = ["-created_at"]

    @property
    def is_low_stock(self):
        return self.stock <= 5

    @property
    def has_discount(self):
        return bool(self.mrp and self.mrp > self.price)

    @property
    def discount_amount(self):
        if self.has_discount:
            return self.mrp - self.price
        return 0

    @property
    def discount_percentage(self):
        if self.has_discount and self.mrp > 0:
            return round(((self.mrp - self.price) / self.mrp) * 100)
        return 0

    @property
    def total_size_stock(self):
        """Total stock across all sizes. Falls back to self.stock if no sizes defined."""
        from django.db.models import Sum
        total = self.sizes.aggregate(t=Sum('stock'))['t']
        if total is not None:
            return total
        return self.stock

    @property
    def has_sizes(self):
        return self.sizes.exists()

    @property
    def has_colors(self):
        return self.colors.exists()

    @property
    def available_colors(self):
        return self.colors.all()

    @property
    def available_sizes(self):
        return self.sizes.filter(stock__gt=0)

    @property
    def is_out_of_stock(self):
        if self.has_sizes:
            return self.total_size_stock == 0
        return self.stock == 0

    @property
    def review_count(self):
        return self.reviews.count()

    @property
    def average_rating(self):
        from django.db.models import Avg
        avg = self.reviews.aggregate(a=Avg('rating'))['a']
        if avg is not None:
            return round(float(avg), 1)
        return 4.8

    @property
    def has_reviews(self):
        return self.reviews.exists()

    @property
    def all_images(self):
        """Returns list of all images for the product: featured image first, followed by additional gallery images."""
        imgs = []
        if self.image:
            imgs.append({'url': self.image.url, 'id': 'main', 'is_main': True})
        for pi in self.images.all():
            if pi.image:
                imgs.append({'url': pi.image.url, 'id': pi.id, 'is_main': False, 'obj': pi})
        return imgs

    @property
    def has_multiple_images(self):
        count = 1 if self.image else 0
        return (count + self.images.count()) > 1

    @property
    def total_images_count(self):
        count = 1 if self.image else 0
        return count + self.images.count()

    @property
    def customer_photos_list(self):
        photos = []
        for r in self.reviews.all():
            if r.image:
                photos.append({'url': r.image.url, 'user': r.user.get_full_name() or r.user.username, 'review': r})
            if r.image2:
                photos.append({'url': r.image2.url, 'user': r.user.get_full_name() or r.user.username, 'review': r})
        return photos

class Favourite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favourites")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="favourited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.product}"


class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    size = models.CharField(max_length=20, blank=True, default='')
    color = models.CharField(max_length=50, blank=True, default='')
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product", "size", "color")
        ordering = ["-added_at"]

    @property
    def subtotal(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.user} - {self.product} x {self.quantity}"


class Order(models.Model):
    STATUS_CHOICES = [
        ("placed", "Placed"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders")
    product_name = models.CharField(max_length=200)
    size = models.CharField(max_length=20, blank=True, default='')
    color = models.CharField(max_length=50, blank=True, default='')
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    city = models.CharField(max_length=80)
    pincode = models.CharField(max_length=6)

    payment_method = models.CharField(max_length=50, default="Google Pay / UPI")
    payment_status = models.CharField(max_length=30, default="Paid Online")
    transaction_id = models.CharField(max_length=100, blank=True, null=True)

    delivery_charge = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="placed")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def items_subtotal(self):
        return self.unit_price * self.quantity

    @property
    def total(self):
        from decimal import Decimal
        sub = self.unit_price * self.quantity
        deliv = Decimal(str(self.delivery_charge or 0))
        gst = Decimal(str(self.gst_amount or 0))
        return sub + deliv + gst

    def __str__(self):
        return f"Order #{self.pk} - {self.product_name}"


class AdminNotification(models.Model):
    NOTIFICATION_TYPES = [
        ("product_intent", "High Product Interest"),
        ("long_visit", "Long Site Visit"),
        ("cart_abandoned", "Abandoned Cart"),
        ("new_order", "New Order Placed"),
    ]

    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES, default="product_intent")
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.created_at.strftime('%d %b %H:%M')})"


class ProductSize(models.Model):
    SIZE_CHOICES = [
        ('XS', 'XS'),
        ('S', 'S'),
        ('M', 'M'),
        ('L', 'L'),
        ('XL', 'XL'),
        ('XXL', 'XXL'),
        ('3XL', '3XL'),
        ('Free Size', 'Free Size'),
    ]

    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='sizes')
    size = models.CharField(max_length=20, choices=SIZE_CHOICES)
    stock = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('product', 'size')
        ordering = [
            models.Case(
                models.When(size='XS', then=0),
                models.When(size='S', then=1),
                models.When(size='M', then=2),
                models.When(size='L', then=3),
                models.When(size='XL', then=4),
                models.When(size='XXL', then=5),
                models.When(size='3XL', then=6),
                models.When(size='Free Size', then=7),
                default=8,
                output_field=models.IntegerField(),
            )
        ]

    def __str__(self):
        return f"{self.product.name} - {self.size} ({self.stock})"


class ProductColor(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='colors')
    name = models.CharField(max_length=50, help_text="e.g. Wine Red, Emerald Green, Royal Blue")
    color_code = models.CharField(max_length=25, default="#0f3834", help_text="Hex code e.g. #0f3834")
    image = models.ImageField(upload_to="products/colors/", blank=True, null=True, help_text="Optional variant photo for this color")

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class ProductImage(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to="products/gallery/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"{self.product.name} Gallery #{self.id}"


class StoreSetting(models.Model):
    store_name = models.CharField(max_length=120, default="NYRA")
    logo = models.ImageField(
        upload_to="store/logo/",
        blank=True,
        null=True,
        help_text="Official Store Logo (used in Header, Footer, Admin, and Login pages)"
    )
    phone = models.CharField(max_length=25, default="+91 98765 43210")
    whatsapp = models.CharField(max_length=25, default="+91 98765 43210")
    upi_id = models.CharField(max_length=100, default="9847012345@okaxis")
    email = models.EmailField(default="care@nyra.com")
    address = models.CharField(max_length=255, default="Kochi, Kerala, India - 682001")
    announcement = models.CharField(
        max_length=255,
        default="Complimentary Express Shipping Across India | Direct Google Pay & UPI Accepted"
    )

    # Amazon-style Delivery Charges & GST Configuration
    delivery_charge = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=50.00,
        help_text="Standard delivery charge in ₹ (e.g. 50.00)"
    )
    free_delivery_above = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=999.00,
        help_text="Free delivery for orders above this amount in ₹ (e.g. 999.00). Set to 0 to disable."
    )
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=5.00,
        help_text="GST percentage rate (e.g. 5.00 for 5% apparel GST)"
    )

    # Bank Account Details
    bank_account_name = models.CharField(max_length=150, blank=True, default="NYRA BOUTIQUE")
    bank_name = models.CharField(max_length=150, blank=True, default="State Bank of India")
    bank_account_number = models.CharField(max_length=50, blank=True, default="")
    bank_ifsc = models.CharField(max_length=30, blank=True, default="")
    bank_branch = models.CharField(max_length=100, blank=True, default="Kochi")

    # Automated WhatsApp API Configuration
    whatsapp_auto_notifications = models.BooleanField(
        default=True,
        help_text="Send automated WhatsApp notifications for Product Intent, Cart, and Order Shipping"
    )
    whatsapp_api_provider = models.CharField(
        max_length=50,
        default="meta_cloud",
        choices=[
            ("meta_cloud", "Meta WhatsApp Cloud API (Official)"),
            ("ultramsg", "UltraMsg API"),
            ("custom_webhook", "Custom Gateway / Webhook")
        ]
    )
    whatsapp_phone_number_id = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="Meta Phone Number ID (from Meta Developers Portal)"
    )
    whatsapp_access_token = models.CharField(
        max_length=500,
        blank=True,
        default="",
        help_text="Meta Permanent Access Token"
    )
    whatsapp_instance_id = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="UltraMsg Instance ID (e.g. instance12345)"
    )

    # Brand Story Banner (User Dashboard Intro Section)
    story_show = models.BooleanField(
        default=True,
        help_text="Display the Brand Story intro banner above footer in User Dashboard"
    )
    story_tag = models.CharField(
        max_length=100,
        default="The NYRA Promise",
        blank=True
    )
    story_title = models.CharField(
        max_length=255,
        default="Pure Luxury Weaves, Designed for Everyday Splendor",
        blank=True
    )
    story_description = models.TextField(
        default="Every piece in our collection is carefully curated with high-grade breathable fabrics, precision tailoring, and timeless aesthetics that make you feel confident, radiant, and effortlessly comfortable.",
        blank=True
    )
    story_stat1_value = models.CharField(
        max_length=50,
        default="10k+",
        blank=True
    )
    story_stat1_label = models.CharField(
        max_length=100,
        default="Happy Customers",
        blank=True
    )
    story_stat2_value = models.CharField(
        max_length=50,
        default="100%",
        blank=True
    )
    story_stat2_label = models.CharField(
        max_length=100,
        default="Pure Fabrics",
        blank=True
    )
    story_badge_title = models.CharField(
        max_length=150,
        default="Authentic Indian Collections",
        blank=True
    )
    story_badge_subtitle = models.CharField(
        max_length=255,
        default="Chanderi • Mulmul • Pure Cotton • Silk Blends",
        blank=True
    )

    # Website Footer Customization & Social Media Links
    footer_about = models.TextField(
        default="Thoughtfully designed women's ethnic & contemporary collections for everyday elegance and festive celebrations. Designed with care in India.",
        blank=True
    )
    instagram_url = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Instagram profile URL"
    )
    facebook_url = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Facebook page URL"
    )
    youtube_url = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="YouTube channel URL"
    )
    twitter_url = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Twitter / X profile URL"
    )
    pinterest_url = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Pinterest profile URL"
    )
    footer_copyright_text = models.CharField(
        max_length=255,
        default="All rights reserved.",
        blank=True
    )

    @property
    def whatsapp_clean(self):
        """Returns clean WhatsApp digits formatted with country code (defaults to 91 if 10 digits)"""
        raw = "".join(filter(str.isdigit, str(self.whatsapp or "")))
        if len(raw) == 10:
            return "91" + raw
        if len(raw) == 11 and raw.startswith("0"):
            return "91" + raw[1:]
        return raw or "919876543210"

    @property
    def whatsapp_url(self):
        return f"https://wa.me/{self.whatsapp_clean}"

    @property
    def logo_url(self):
        if self.logo and hasattr(self.logo, 'url'):
            try:
                return self.logo.url
            except Exception:
                pass
        from django.templatetags.static import static
        return static('images/logo_emblem.png')

    def calculate_delivery_charge(self, subtotal):
        from decimal import Decimal
        sub = Decimal(str(subtotal or 0))
        if self.free_delivery_above and self.free_delivery_above > 0 and sub >= self.free_delivery_above:
            return Decimal('0.00')
        return Decimal(str(self.delivery_charge or 0))

    def calculate_gst(self, subtotal):
        from decimal import Decimal
        sub = Decimal(str(subtotal or 0))
        if self.gst_percentage and self.gst_percentage > 0:
            return round((sub * Decimal(str(self.gst_percentage))) / Decimal('100.00'), 2)
        return Decimal('0.00')

    def calculate_order_total(self, subtotal):
        from decimal import Decimal
        sub = Decimal(str(subtotal or 0))
        deliv = self.calculate_delivery_charge(sub)
        gst = self.calculate_gst(sub)
        return sub + deliv + gst

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj

    def __str__(self):
        return f"{self.store_name} ({self.phone})"


class ProductReview(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="product_reviews")
    rating = models.PositiveSmallIntegerField(default=5)
    title = models.CharField(max_length=150, blank=True)
    comment = models.TextField()
    image = models.ImageField(upload_to="reviews/", blank=True, null=True)
    image2 = models.ImageField(upload_to="reviews/", blank=True, null=True)
    is_verified_purchase = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("product", "user")

    def __str__(self):
        return f"{self.user} - {self.product.name} ({self.rating}★)"


class WhatsAppMessageLog(models.Model):
    MESSAGE_TYPES = [
        ('order_placed', 'Order Placed'),
        ('order_shipped', 'Order Shipped'),
        ('cart_added', 'Added to Cart'),
        ('product_intent', 'High Product Interest'),
        ('custom', 'Custom Message'),
    ]

    phone = models.CharField(max_length=30)
    recipient_name = models.CharField(max_length=150, blank=True)
    message_type = models.CharField(max_length=50, choices=MESSAGE_TYPES, default='custom')
    message = models.TextField()
    status = models.CharField(max_length=30, default='sent')  # 'sent', 'simulated', 'failed'
    response_payload = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"WhatsApp ({self.get_message_type_display()}) to {self.phone} [{self.status}]"
