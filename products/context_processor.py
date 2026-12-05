from django.db.models import Sum
from .models import CartItem, Favourite, Category, StoreSetting, AdminNotification


def cart_count(request):
    data = {
        "cart_count": 0,
        "wishlist_count": 0,
        "nav_categories": Category.objects.all(),
        "store_settings": StoreSetting.get_settings(),
        "unread_notifications_count": 0,
        "recent_notifications": [],
    }
    if request.user.is_authenticated:
        if request.user.is_staff:
            data["unread_notifications_count"] = AdminNotification.objects.filter(is_read=False).count()
            data["recent_notifications"] = AdminNotification.objects.all()[:6]
        else:
            data["cart_count"] = (
                CartItem.objects.filter(user=request.user, product__status=True)
                .aggregate(n=Sum("quantity"))["n"]
                or 0
            )
            data["wishlist_count"] = (
                Favourite.objects.filter(user=request.user, product__status=True).count()
            )
    return data