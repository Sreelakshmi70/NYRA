from django.contrib import admin
from .models import Category, Product, ProductSize, ProductColor, ProductImage, Order, Favourite, CartItem, StoreSetting, AdminNotification, ProductReview

admin.site.site_header = "NYRA Luxury Fashion — Control Panel"
admin.site.site_title = "NYRA Admin Portal"
admin.site.index_title = "Store Administration & Inventory Management"


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    min_num = 0


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 1
    min_num = 0


class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1
    min_num = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "price", "mrp", "stock", "sizes_summary", "colors_summary", "status", "created_at")
    list_filter = ("status", "category")
    list_editable = ("stock", "status", "price", "mrp")
    search_fields = ("name", "sku", "description")
    inlines = [ProductImageInline, ProductSizeInline, ProductColorInline]
    date_hierarchy = "created_at"

    @admin.display(description="Size Variants")
    def sizes_summary(self, obj):
        sizes = obj.sizes.all()
        if not sizes:
            return "—"
        return ", ".join(f"{s.size}: {s.stock}" for s in sizes)

    @admin.display(description="Color Variants")
    def colors_summary(self, obj):
        colors = obj.colors.all()
        if not colors:
            return "—"
        return ", ".join(c.name for c in colors)


@admin.register(ProductSize)
class ProductSizeAdmin(admin.ModelAdmin):
    list_display = ("product", "size", "stock")
    list_filter = ("size",)
    list_editable = ("stock",)
    search_fields = ("product__name", "product__sku")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "product_name", "size", "user", "quantity", "items_subtotal", "delivery_charge", "gst_amount", "total", "status", "created_at")
    list_filter = ("status", "created_at")
    list_editable = ("status",)
    search_fields = ("product_name", "full_name", "phone", "user__username")
    date_hierarchy = "created_at"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "product_count")
    search_fields = ("name",)

    @admin.display(description="Products Count")
    def product_count(self, obj):
        return obj.products.count()


@admin.register(StoreSetting)
class StoreSettingAdmin(admin.ModelAdmin):
    list_display = ("store_name", "delivery_charge", "free_delivery_above", "gst_percentage", "phone", "whatsapp", "email", "upi_id")
    fieldsets = (
        ("Store Identity & Contact Details", {
            "fields": ("store_name", "logo", "phone", "whatsapp", "email", "address", "announcement", "upi_id")
        }),
        ("Delivery Charges & GST / Tax Settings (Amazon Style)", {
            "fields": ("delivery_charge", "free_delivery_above", "gst_percentage")
        }),
        ("Brand Story / Intro Banner (User Dashboard)", {
            "fields": (
                "story_show", "story_tag", "story_title", "story_description",
                "story_stat1_value", "story_stat1_label",
                "story_stat2_value", "story_stat2_label",
                "story_badge_title", "story_badge_subtitle"
            )
        }),
        ("Website Footer & Social Media Links", {
            "fields": (
                "footer_about", "instagram_url", "facebook_url", "youtube_url", "footer_copyright_text"
            )
        }),
        ("Official Bank Account Details", {
            "fields": ("bank_account_name", "bank_name", "bank_account_number", "bank_ifsc", "bank_branch")
        }),
        ("Automated WhatsApp Notifications Engine", {
            "fields": (
                "whatsapp_auto_notifications", "whatsapp_api_provider",
                "whatsapp_phone_number_id", "whatsapp_access_token", "whatsapp_instance_id"
            )
        }),
    )


@admin.register(Favourite)
class FavouriteAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "created_at")
    search_fields = ("user__username", "product__name")
    date_hierarchy = "created_at"


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "size", "quantity", "added_at")
    search_fields = ("user__username", "product__name")
    date_hierarchy = "added_at"


@admin.register(AdminNotification)
class AdminNotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "notification_type", "is_read", "created_at")
    list_filter = ("is_read", "notification_type")
    list_editable = ("is_read",)
    search_fields = ("title", "message")
    date_hierarchy = "created_at"


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "title", "is_verified_purchase", "created_at")
    list_filter = ("rating", "is_verified_purchase", "created_at")
    search_fields = ("product__name", "user__username", "title", "comment")
    date_hierarchy = "created_at"

