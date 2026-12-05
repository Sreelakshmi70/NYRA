from django.urls import path
from . import views

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('product-form/', views.product_create, name='product_add'),
    path('product-edit/<int:pk>/', views.product_edit, name='product_edit'),
    path('<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('products/<int:pk>/view/', views.product_detail, name='product_detail'),
    path('products/<int:pk>/review/', views.add_product_review, name='add_product_review'),
    path('reviews/<int:pk>/delete/', views.delete_product_review, name='delete_product_review'),

    # Customer Reviews Management (Admin CRUD)
    path('admin/reviews/', views.admin_review_list, name='admin_review_list'),
    path('admin/reviews/add/', views.admin_review_create, name='admin_review_create'),
    path('admin/reviews/<int:pk>/edit/', views.admin_review_edit, name='admin_review_edit'),
    path('admin/reviews/<int:pk>/delete/', views.admin_review_delete, name='admin_review_delete'),

    # Category Management (Admin)
    path('category/add/', views.category_create, name='category_add'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),

    # Store Settings & Policies
    path('admin/settings/', views.store_settings_view, name='store_settings'),
    path('policies/', views.policies_view, name='policies'),

    # Live Visitor Tracking & Admin Notifications
    path('track-activity/', views.track_activity, name='track_activity'),
    path('admin/notifications/', views.admin_notifications_view, name='admin_notifications'),
    path('admin/notifications/<int:pk>/delete/', views.delete_notification, name='delete_notification'),
    path('admin/notifications/clear-read/', views.clear_all_read_notifications, name='clear_all_read_notifications'),
    path('notifications/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),

    # Favourites / Wishlist
    path('<int:pk>/favourite/', views.toggle_favourite, name='toggle_favourite'),
    path('favourites/', views.favourites, name='favourites'),

    # Buy Now + Orders
    path('<int:pk>/buy/', views.buy_now, name='buy_now'),
    path('orders/', views.my_orders, name='my_orders'),
    path('orders/<int:pk>/status/', views.update_order_status, name='update_order_status'),
    path('orders/<int:pk>/success/', views.order_success, name='order_success'),

    # Cart & Checkout
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:pk>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:pk>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:pk>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/checkout/', views.checkout, name='checkout'),
    path('cart/success/', views.checkout_success, name='checkout_success'),

    # About & Contact Pages
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
]
