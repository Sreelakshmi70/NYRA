from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import Http404, JsonResponse
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, Sum, Avg
from functools import wraps
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import uuid
import json

from .forms import ProductForm, ProductSizeFormSet, ProductColorFormSet, OrderForm, DeliveryForm, StoreSettingForm, CategoryForm, ProductReviewForm, AdminProductReviewForm
from .models import Product, ProductSize, ProductImage, Category, Favourite, Order, CartItem, StoreSetting, AdminNotification, ProductReview, WhatsAppMessageLog
from .whatsapp_service import notify_order_shipped, notify_order_placed, notify_cart_added, notify_product_intent, get_user_whatsapp_phone


def admin_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, "You do not have permission to access the admin portal.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


# -------------------------------------------------------------
# DASHBOARD (Storefront for visitors/users, Management for staff)
# -------------------------------------------------------------
def dashboard(request):
    if request.user.is_authenticated and request.user.is_staff:
        # If admin clicks live preview query param, show storefront
        if request.GET.get('preview') == '1':
            return user_dashboard(request)
        return admin_dashboard(request)
    return user_dashboard(request)


@admin_required
def admin_dashboard(request):
    total_products = Product.objects.count()
    active_products = Product.objects.filter(status=True).count()
    inactive_products = Product.objects.filter(status=False).count()
    low_stock = Product.objects.filter(stock__lte=5).count()

    low_stock_items = Product.objects.filter(stock__lte=5).order_by('stock')[:5]
    recent_products = Product.objects.select_related('category').order_by('-created_at')[:6]
    category_counts = Category.objects.annotate(
        product_count=Count('products')
    ).order_by('-product_count')

    # Orders overview
    total_orders = Order.objects.count()
    recent_orders = Order.objects.select_related('product', 'user').order_by('-created_at')[:6]
    total_revenue = sum(o.total for o in Order.objects.exclude(status='cancelled'))

    # Live Intent Notifications
    recent_notifications = AdminNotification.objects.all()[:25]
    unread_notifications = AdminNotification.objects.filter(is_read=False).count()

    # Active Abandoned Cart Reminders for Customers
    cart_user_ids = CartItem.objects.filter(product__status=True).values_list('user', flat=True).distinct()
    cart_reminders = []
    for uid in cart_user_ids:
        items = CartItem.objects.filter(user_id=uid, product__status=True).select_related('product', 'user')
        if items.exists():
            user_obj = items[0].user
            user_name = user_obj.get_full_name() or user_obj.username
            # Check user phone from last placed order or profile attribute
            user_phone = getattr(user_obj, 'phone', '') or ''
            if not user_phone:
                last_order = Order.objects.filter(user=user_obj).order_by('-created_at').first()
                if last_order:
                    user_phone = last_order.phone
            
            cart_total = sum(i.subtotal for i in items)
            item_names = ", ".join([f"{i.product.name} (x{i.quantity})" for i in items])
            
            # Clean phone for WhatsApp wa.me link
            clean_phone = "".join(filter(str.isdigit, str(user_phone)))
            if clean_phone and len(clean_phone) == 10:
                clean_phone = "91" + clean_phone
            
            cart_reminders.append({
                'user': user_obj,
                'name': user_name,
                'phone': user_phone,
                'clean_phone': clean_phone,
                'items': items,
                'item_names': item_names,
                'total': cart_total,
                'count': items.count(),
                'latest_add': items.order_by('-added_at').first().added_at,
            })

    context = {
        'total_products': total_products,
        'active_products': active_products,
        'inactive_products': inactive_products,
        'low_stock': low_stock,
        'low_stock_items': low_stock_items,
        'recent_products': recent_products,
        'category_counts': category_counts,
        'total_orders': total_orders,
        'recent_orders': recent_orders,
        'total_revenue': total_revenue,
        'recent_notifications': recent_notifications,
        'unread_notifications': unread_notifications,
        'cart_reminders': cart_reminders,
    }
    return render(request, 'products/dashboard.html', context)


def user_dashboard(request):
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    sort = request.GET.get('sort', 'newest')
    price_range = request.GET.get('price_range', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    products = Product.objects.filter(status=True).select_related('category').prefetch_related('colors')
    if q:
        clean_q = q.replace('#', '').strip()
        words = clean_q.split()

        q_no_dash = clean_q.replace('-', '').replace(' ', '')
        q_hyphen = clean_q.replace(' ', '-')
        q_space = clean_q.replace('-', ' ')

        # Search by Product Code, Name, Category, Colour, and Description
        full_filter = (
            Q(sku__icontains=clean_q) |
            Q(name__icontains=clean_q) |
            Q(category__name__icontains=clean_q) |
            Q(colors__name__icontains=clean_q) |
            Q(description__icontains=clean_q) |
            Q(sku__icontains=q_hyphen) |
            Q(sku__icontains=q_space)
        )
        if q_no_dash and q_no_dash != clean_q:
            full_filter |= Q(sku__icontains=q_no_dash)

        # Multi-word intelligent search (e.g. "Red Kurti" -> Colour Red + Category Kurti)
        if len(words) > 1:
            multi_filter = Q()
            for w in words:
                w_no_dash = w.replace('-', '')
                sub_q = (
                    Q(sku__icontains=w) |
                    Q(name__icontains=w) |
                    Q(category__name__icontains=w) |
                    Q(colors__name__icontains=w) |
                    Q(description__icontains=w)
                )
                if w_no_dash and w_no_dash != w:
                    sub_q |= Q(sku__icontains=w_no_dash)
                multi_filter &= sub_q
            products = products.filter(full_filter | multi_filter).distinct()
        else:
            products = products.filter(full_filter).distinct()
    if category:
        products = products.filter(category_id=category)

    # Price range filter logic (supports presets like 200-300, 0-500, 500-1000, 3000-above, and custom min_price / max_price)
    if price_range:
        if '-' in price_range:
            parts = price_range.split('-')
            if parts[0].isdigit() and not min_price:
                min_price = parts[0]
            if parts[1].isdigit() and not max_price:
                max_price = parts[1]
        elif price_range.endswith('+') or 'above' in price_range:
            clean_p = price_range.replace('+', '').replace('above', '').replace('-', '').strip()
            if clean_p.isdigit() and not min_price:
                min_price = clean_p

    if min_price:
        try:
            min_val = float(min_price)
            products = products.filter(price__gte=min_val)
        except ValueError:
            min_price = ''

    if max_price:
        try:
            max_val = float(max_price)
            products = products.filter(price__lte=max_val)
        except ValueError:
            max_price = ''

    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')

    page_obj = Paginator(products, 12).get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    fav_ids = set()
    if request.user.is_authenticated and not request.user.is_staff:
        fav_ids = set(
            Favourite.objects.filter(user=request.user).values_list('product_id', flat=True)
        )

    categories = Category.objects.annotate(prod_count=Count('products', filter=Q(products__status=True))).order_by('name')

    featured_product = Product.objects.filter(status=True, image__isnull=False).exclude(image='').first()

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'featured_product': featured_product,
        'q': q,
        'selected_category': category,
        'sort': sort,
        'price_range': price_range,
        'min_price': min_price,
        'max_price': max_price,
        'query_string': params.urlencode(),
        'fav_ids': fav_ids,
        'total_items': products.count(),
    }
    return render(request, 'products/user_dashboard.html', context)


# -------------------------------------------------------------
# PRODUCT CRUD (Admin)
# -------------------------------------------------------------
@admin_required
def product_create(request):
    category_form = CategoryForm()
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        size_formset = ProductSizeFormSet(request.POST, prefix='sizes')
        color_formset = ProductColorFormSet(request.POST, request.FILES, prefix='colors')
        if form.is_valid() and size_formset.is_valid() and color_formset.is_valid():
            prod = form.save()
            size_formset.instance = prod
            size_formset.save()
            color_formset.instance = prod
            color_formset.save()

            # Save additional Instagram-style gallery images
            gallery_files = request.FILES.getlist('additional_images')
            for f in gallery_files:
                ProductImage.objects.create(product=prod, image=f)

            messages.success(request, f'Product "{prod.name}" has been successfully added!')
            return redirect('product_list')
        else:
            messages.error(request, 'Please resolve the highlighted errors below.')
    else:
        form = ProductForm()
        size_formset = ProductSizeFormSet(prefix='sizes')
        color_formset = ProductColorFormSet(prefix='colors')

    return render(request, 'products/product_form.html', {
        'form': form,
        'size_formset': size_formset,
        'color_formset': color_formset,
        'category_form': category_form,
        'page_title': 'Add New Product',
    })


def product_list(request):
    if not (request.user.is_authenticated and request.user.is_staff):
        return user_dashboard(request)

    products = Product.objects.select_related('category')

    search = request.GET.get('search', '').strip()
    category = request.GET.get('category', '')
    status = request.GET.get('status', '')
    stock = request.GET.get('stock', '')

    if search:
        products = products.filter(Q(name__icontains=search) | Q(sku__icontains=search))
    if category:
        products = products.filter(category_id=category)
    if status == 'active':
        products = products.filter(status=True)
    elif status == 'inactive':
        products = products.filter(status=False)
    if stock == 'low':
        products = products.filter(stock__lte=5, stock__gt=0)
    elif stock == 'out':
        products = products.filter(stock=0)

    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'total_count': paginator.count,
        'categories': Category.objects.all(),
        'search': search,
        'selected_category': category,
        'selected_status': status,
        'selected_stock': stock,
        'query_string': params.urlencode(),
    }
    return render(request, 'products/product_list.html', context)


@admin_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    category_form = CategoryForm()

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        size_formset = ProductSizeFormSet(request.POST, instance=product, prefix='sizes')
        color_formset = ProductColorFormSet(request.POST, request.FILES, instance=product, prefix='colors')
        if form.is_valid() and size_formset.is_valid() and color_formset.is_valid():
            form.save()
            size_formset.save()
            color_formset.save()

            # Delete selected gallery images
            delete_ids = request.POST.getlist('delete_image_ids')
            if delete_ids:
                ProductImage.objects.filter(product=product, id__in=delete_ids).delete()

            # Save newly uploaded gallery images
            gallery_files = request.FILES.getlist('additional_images')
            for f in gallery_files:
                ProductImage.objects.create(product=product, image=f)

            messages.success(request, f'Product "{product.name}" has been successfully updated!')
            return redirect('product_list')
        else:
            messages.error(request, 'Please resolve the highlighted errors below.')
    else:
        form = ProductForm(instance=product)
        size_formset = ProductSizeFormSet(instance=product, prefix='sizes')
        color_formset = ProductColorFormSet(instance=product, prefix='colors')

    return render(request, 'products/product_form.html', {
        'form': form,
        'size_formset': size_formset,
        'color_formset': color_formset,
        'category_form': category_form,
        'page_title': 'Edit Product',
        'is_edit': True,
        'gallery_images': product.images.all(),
    })


@admin_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f'Product "{name}" has been permanently removed.')
        return redirect('product_list')

    return render(request, 'products/product_confirm_delete.html', {
        'product': product,
    })


# -------------------------------------------------------------
# CATEGORY CRUD (Admin Management)
# -------------------------------------------------------------
@admin_required
def category_list(request):
    categories = Category.objects.annotate(product_count=Count('products')).order_by('name')
    form = CategoryForm()
    return render(request, 'products/category_list.html', {
        'categories': categories,
        'form': form,
    })


@admin_required
@require_POST
def category_create(request):
    form = CategoryForm(request.POST)
    if form.is_valid():
        cat = form.save()
        messages.success(request, f'Category "{cat.name}" added successfully!')
    else:
        messages.error(request, 'Could not add category. Name must be unique and non-empty.')
    return redirect(request.META.get('HTTP_REFERER', 'category_list'))


@admin_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'Category "{category.name}" updated successfully!')
            return redirect('category_list')
        else:
            messages.error(request, 'Failed to update category. Ensure the name is unique.')
    else:
        form = CategoryForm(instance=category)

    return render(request, 'products/category_edit.html', {
        'category': category,
        'form': form,
    })


@admin_required
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    prod_count = category.products.count()
    if prod_count > 0:
        messages.error(
            request,
            f'Cannot delete category "{category.name}" because {prod_count} product(s) are currently attached to it. Please reassign or delete those products first.'
        )
        return redirect('category_list')

    name = category.name
    category.delete()
    messages.success(request, f'Category "{name}" has been deleted successfully.')
    return redirect('category_list')


# -------------------------------------------------------------
# PRODUCT DETAIL & STORE SETTINGS
# -------------------------------------------------------------
def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    if not (request.user.is_authenticated and request.user.is_staff) and not product.status:
        raise Http404

    is_favourite = False
    fav_ids = set()
    if request.user.is_authenticated and not request.user.is_staff:
        fav_ids = set(Favourite.objects.filter(user=request.user).values_list('product_id', flat=True))
        is_favourite = product.pk in fav_ids

    related_products = Product.objects.filter(category=product.category, status=True).exclude(pk=product.pk)[:4]
    sizes = product.sizes.all()
    colors = product.colors.all()

    # User review and all reviews
    user_review = None
    has_purchased = False
    if request.user.is_authenticated:
        user_review = ProductReview.objects.filter(product=product, user=request.user).first()
        if request.user.is_staff:
            has_purchased = True
        else:
            has_purchased = Order.objects.filter(user=request.user, product=product).exists()

    review_form = ProductReviewForm(instance=user_review)
    reviews = product.reviews.select_related('user').all()

    # Rating statistics
    total_reviews = reviews.count()
    if total_reviews > 0:
        avg_rating = round(float(reviews.aggregate(Avg('rating'))['rating__avg'] or 5.0), 1)
        breakdown = {i: 0 for i in range(1, 6)}
        counts = reviews.values('rating').annotate(c=Count('id'))
        for item in counts:
            breakdown[item['rating']] = item['c']
        percentages = {i: int((breakdown[i] / total_reviews) * 100) for i in range(1, 6)}
    else:
        avg_rating = 4.8
        breakdown = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
        percentages = {5: 90, 4: 10, 3: 0, 2: 0, 1: 0}

    customer_photos = product.customer_photos_list

    return render(request, 'products/product_detail.html', {
        'product': product,
        'is_favourite': is_favourite,
        'fav_ids': fav_ids,
        'related_products': related_products,
        'sizes': sizes,
        'colors': colors,
        'reviews': reviews,
        'total_reviews': total_reviews,
        'avg_rating': avg_rating,
        'rating_breakdown': breakdown,
        'rating_percentages': percentages,
        'customer_photos': customer_photos,
        'review_form': review_form,
        'user_review': user_review,
        'has_purchased': has_purchased,
    })


@login_required
def add_product_review(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        existing_review = ProductReview.objects.filter(product=product, user=request.user).first()
        form = ProductReviewForm(request.POST, request.FILES, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            if request.user.is_staff or Order.objects.filter(user=request.user, product=product).exists():
                review.is_verified_purchase = True
            review.save()
            messages.success(request, 'Thank you! Your product review & photos have been published.')
        else:
            messages.error(request, 'Please select a star rating and enter your review comment.')
    return redirect(f"{reverse('product_detail', kwargs={'pk': product.pk})}#reviews-section")


@login_required
@require_POST
def delete_product_review(request, pk):
    review = get_object_or_404(ProductReview, pk=pk)
    if not request.user.is_staff and review.user != request.user:
        messages.error(request, "You do not have permission to delete this review.")
        return redirect('dashboard')
    prod_pk = review.product.pk
    review.delete()
    messages.success(request, 'Review has been successfully deleted.')
    return redirect(f"{reverse('product_detail', kwargs={'pk': prod_pk})}#reviews-section")


# -------------------------------------------------------------
# CUSTOMER REVIEWS CRUD (Store Administrator Management)
# -------------------------------------------------------------
@admin_required
def admin_review_list(request):
    reviews = ProductReview.objects.select_related('product', 'user').order_by('-created_at')

    product_id = request.GET.get('product', '')
    rating = request.GET.get('rating', '')
    q = request.GET.get('q', '').strip()

    if product_id:
        reviews = reviews.filter(product_id=product_id)
    if rating:
        reviews = reviews.filter(rating=rating)
    if q:
        reviews = reviews.filter(
            Q(title__icontains=q) |
            Q(comment__icontains=q) |
            Q(user__username__icontains=q) |
            Q(product__name__icontains=q)
        )

    form = AdminProductReviewForm(initial={
        'user': request.user,
        'rating': 5,
        'is_verified_purchase': True
    })
    if product_id:
        try:
            form.initial['product'] = int(product_id)
        except (ValueError, TypeError):
            pass

    paginator = Paginator(reviews, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    products = Product.objects.filter(status=True).order_by('name')

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'products/review_list.html', {
        'page_obj': page_obj,
        'total_count': paginator.count,
        'form': form,
        'products': products,
        'selected_product': product_id,
        'selected_rating': rating,
        'q': q,
        'query_string': params.urlencode(),
    })


@admin_required
@require_POST
def admin_review_create(request):
    form = AdminProductReviewForm(request.POST, request.FILES)
    if form.is_valid():
        rev = form.save()
        messages.success(request, f'Review for "{rev.product.name}" created successfully!')
    else:
        errs = form.errors.as_text()
        messages.error(request, f'Failed to create review. {errs}')
    return redirect(request.META.get('HTTP_REFERER', 'admin_review_list'))


@admin_required
def admin_review_edit(request, pk):
    review = get_object_or_404(ProductReview.objects.select_related('product', 'user'), pk=pk)
    if request.method == 'POST':
        form = AdminProductReviewForm(request.POST, request.FILES, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, f'Review #{review.pk} for "{review.product.name}" updated successfully!')
            next_url = request.POST.get('next') or reverse('admin_review_list')
            return redirect(next_url)
        else:
            messages.error(request, 'Failed to update review. Please check all fields.')
    else:
        form = AdminProductReviewForm(instance=review)

    return render(request, 'products/review_edit.html', {
        'review': review,
        'form': form,
        'next_url': request.META.get('HTTP_REFERER', reverse('admin_review_list')),
    })


@admin_required
@require_POST
def admin_review_delete(request, pk):
    review = get_object_or_404(ProductReview, pk=pk)
    prod_name = review.product.name
    review.delete()
    messages.success(request, f'Review #{pk} for "{prod_name}" has been permanently removed.')
    return redirect(request.META.get('HTTP_REFERER', 'admin_review_list'))



@admin_required
def store_settings_view(request):
    setting = StoreSetting.get_settings()
    if request.method == 'POST':
        form = StoreSettingForm(request.POST, request.FILES, instance=setting)
        if form.is_valid():
            form.save()
            messages.success(request, 'Store settings, brand logo & details updated successfully!')
            return redirect('store_settings')
    else:
        form = StoreSettingForm(instance=setting)

    whatsapp_logs = WhatsAppMessageLog.objects.all()[:20]

    return render(request, 'products/store_settings.html', {
        'form': form,
        'setting': setting,
        'whatsapp_logs': whatsapp_logs,
    })


@admin_required
@require_POST
def update_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    valid_statuses = dict(Order.STATUS_CHOICES).keys()
    if new_status in valid_statuses:
        order.status = new_status
        order.save(update_fields=['status'])
        messages.success(request, f'Order #NYRA-{order.pk} status updated to "{order.get_status_display()}".')

        # Automatic WhatsApp notification on shipment
        if new_status == 'shipped' and order.phone:
            res = notify_order_shipped(order, request=request)
            if res and res.get('success'):
                messages.info(request, f'Automated WhatsApp shipping message dispatched to {order.phone}.')
            elif res and res.get('status') == 'queued':
                messages.info(request, f'Automated WhatsApp shipping notification logged for {order.phone}.')

    return redirect('my_orders')


# -------------------------------------------------------------
# FAVOURITES
# -------------------------------------------------------------
@login_required
@require_POST
def toggle_favourite(request, pk):
    if request.user.is_staff:
        return JsonResponse({'favourited': False, 'message': 'Admin accounts cannot use favourites.'}, status=403)
    product = get_object_or_404(Product, pk=pk, status=True)
    fav, created = Favourite.objects.get_or_create(user=request.user, product=product)
    if not created:
        fav.delete()
    return JsonResponse({'favourited': created})


@login_required
def favourites(request):
    favs = (
        Favourite.objects.filter(user=request.user, product__status=True)
        .select_related('product__category')
    )
    return render(request, 'products/favourites.html', {'favourites': favs})


# -------------------------------------------------------------
# BUY NOW & ORDERS (Strictly Online Payment: GPay / UPI / Cards)
# -------------------------------------------------------------
@login_required
def buy_now(request, pk):
    product = get_object_or_404(Product, pk=pk, status=True)

    if request.user.is_staff:
        messages.info(request, 'Admin accounts cannot place orders.')
        return redirect('product_detail', pk=pk)

    selected_size = request.GET.get('size', '') or request.POST.get('size', '')
    selected_color = request.GET.get('color', '') or request.POST.get('color', '')

    # Check stock based on whether product has sizes
    if product.has_sizes:
        if not selected_size:
            messages.error(request, 'Please select a size.')
            return redirect('product_detail', pk=pk)
        try:
            size_obj = ProductSize.objects.get(product=product, size=selected_size)
        except ProductSize.DoesNotExist:
            messages.error(request, 'Invalid size selected.')
            return redirect('product_detail', pk=pk)
        if size_obj.stock == 0:
            messages.error(request, f'Size {selected_size} is out of stock.')
            return redirect('product_detail', pk=pk)
        available_stock = size_obj.stock
    else:
        if product.stock == 0:
            messages.error(request, 'Sorry, this product is out of stock.')
            return redirect('product_detail', pk=pk)
        available_stock = product.stock

    setting = StoreSetting.get_settings()
    initial_qty = 1
    initial_subtotal = product.price * initial_qty
    initial_delivery = setting.calculate_delivery_charge(initial_subtotal)
    initial_gst = setting.calculate_gst(initial_subtotal)
    initial_total = initial_subtotal + initial_delivery + initial_gst

    form = OrderForm(
        request.POST or None,
        product=product,
        initial={'full_name': request.user.get_full_name(), 'quantity': 1},
    )
    if form.fields.get('quantity'):
        form.fields['quantity'].widget.attrs['max'] = available_stock

    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            locked = Product.objects.select_for_update().get(pk=product.pk)
            qty = form.cleaned_data['quantity']
            order_subtotal = locked.price * qty
            order_delivery = setting.calculate_delivery_charge(order_subtotal)
            order_gst = setting.calculate_gst(order_subtotal)

            if product.has_sizes:
                locked_size = ProductSize.objects.select_for_update().get(product=locked, size=selected_size)
                if locked_size.stock < qty:
                    form.add_error('quantity', f'Only {locked_size.stock} left in size {selected_size}.')
                else:
                    order = form.save(commit=False)
                    order.user = request.user
                    order.product = locked
                    order.product_name = locked.name
                    order.size = selected_size
                    order.color = selected_color
                    order.unit_price = locked.price
                    order.delivery_charge = order_delivery
                    order.gst_amount = order_gst
                    user_ref = request.POST.get('transaction_ref', '').strip()
                    order.payment_method = request.POST.get('payment_method', 'Google Pay / UPI')
                    order.payment_status = 'Paid Online'
                    order.transaction_id = user_ref if user_ref else f"NYRA-UPI-{uuid.uuid4().hex[:10].upper()}"
                    order.save()

                    locked_size.stock -= qty
                    locked_size.save(update_fields=['stock'])

                    # Also update total stock on product
                    locked.stock = max(0, locked.stock - qty)
                    locked.save(update_fields=['stock', 'updated_at'])

                    AdminNotification.objects.create(
                        notification_type='new_order',
                        title=f"New Paid Order #NYRA-{order.pk}",
                        message=f"{order.full_name} ({order.phone}) placed a paid order for {order.product_name} (Size: {selected_size}, Total: ₹{order.total} [Items: ₹{order_subtotal} + Delivery: ₹{order_delivery} + GST: ₹{order_gst}]) via {order.payment_method}.",
                        link=f"/products/orders/"
                    )
                    # Trigger WhatsApp confirmation
                    notify_order_placed(order, request=request)

                    return redirect('order_success', pk=order.pk)
            else:
                if locked.stock < qty:
                    form.add_error('quantity', f'Only {locked.stock} left in stock.')
                else:
                    order = form.save(commit=False)
                    order.user = request.user
                    order.product = locked
                    order.product_name = locked.name
                    order.color = selected_color
                    order.unit_price = locked.price
                    order.delivery_charge = order_delivery
                    order.gst_amount = order_gst
                    user_ref = request.POST.get('transaction_ref', '').strip()
                    order.payment_method = request.POST.get('payment_method', 'Google Pay / UPI')
                    order.payment_status = 'Paid Online'
                    order.transaction_id = user_ref if user_ref else f"NYRA-UPI-{uuid.uuid4().hex[:10].upper()}"
                    order.save()

                    locked.stock -= qty
                    locked.save(update_fields=['stock', 'updated_at'])

                    AdminNotification.objects.create(
                        notification_type='new_order',
                        title=f"New Paid Order #NYRA-{order.pk}",
                        message=f"{order.full_name} ({order.phone}) placed a paid order for {order.product_name} (Total: ₹{order.total} [Items: ₹{order_subtotal} + Delivery: ₹{order_delivery} + GST: ₹{order_gst}]) via {order.payment_method}.",
                        link=f"/products/orders/"
                    )
                    # Trigger WhatsApp confirmation
                    notify_order_placed(order, request=request)

                    return redirect('order_success', pk=order.pk)

    sizes = product.sizes.all()
    return render(request, 'products/buy_now.html', {
        'product': product,
        'form': form,
        'selected_size': selected_size,
        'selected_color': selected_color,
        'sizes': sizes,
        'available_stock': available_stock,
        'store_settings': setting,
        'initial_qty': initial_qty,
        'initial_subtotal': initial_subtotal,
        'initial_delivery': initial_delivery,
        'initial_gst': initial_gst,
        'initial_total': initial_total,
    })


@login_required
def order_success(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, 'products/order_success.html', {'order': order})


@login_required
def my_orders(request):
    if request.user.is_staff:
        orders = Order.objects.select_related('product', 'user').order_by('-created_at')
    else:
        orders = Order.objects.filter(user=request.user).select_related('product').order_by('-created_at')
    return render(request, 'products/my_orders.html', {'orders': orders})


# -------------------------------------------------------------
# CART (With Abandoned Cart WhatsApp Tracking)
# -------------------------------------------------------------
def _cart_items(user):
    return (
        CartItem.objects.filter(user=user, product__status=True)
        .select_related('product__category')
    )


def _cart_count(user):
    return sum(i.quantity for i in _cart_items(user))


@login_required
@require_POST
def add_to_cart(request, pk):
    wants_json = request.headers.get('x-requested-with') == 'XMLHttpRequest'
    product = get_object_or_404(Product, pk=pk, status=True)
    selected_size = request.POST.get('size', '') or ''
    selected_color = request.POST.get('color', '') or ''

    def respond(ok, msg, status=200):
        if wants_json:
            return JsonResponse(
                {'ok': ok, 'message': msg, 'count': _cart_count(request.user)},
                status=status,
            )
        if ok:
            messages.success(request, msg)
            return redirect('cart')
        messages.error(request, msg)
        return redirect('product_detail', pk=pk)

    if request.user.is_staff:
        return respond(False, 'Admin accounts cannot use the cart.', 403)

    # Check if product has sizes and validate
    if product.has_sizes:
        if not selected_size:
            return respond(False, 'Please select a size.', 400)
        try:
            size_obj = ProductSize.objects.get(product=product, size=selected_size)
        except ProductSize.DoesNotExist:
            return respond(False, 'Invalid size selected.', 400)
        if size_obj.stock == 0:
            return respond(False, f'Size {selected_size} is out of stock.', 400)
        available_stock = size_obj.stock
    else:
        if product.stock == 0:
            return respond(False, 'Sorry, this product is out of stock.', 400)
        available_stock = product.stock

    item, created = CartItem.objects.get_or_create(
        user=request.user, product=product, size=selected_size, color=selected_color
    )
    if not created:
        if item.quantity >= available_stock:
            return respond(False, f'Only {available_stock} available, all are already in your cart.', 400)
        item.quantity += 1
        item.save(update_fields=['quantity'])

    # Track admin alert for cart addition
    user_name = request.user.get_full_name() or request.user.username
    AdminNotification.objects.create(
        notification_type='cart_abandoned',
        title=f"Cart Updated: {product.name}",
        message=f"{user_name} added {product.name} (Qty in cart: {item.quantity}) to their shopping bag. Ready for WhatsApp reminder follow-up.",
        link=f"/products/products/{product.pk}/view/"
    )

    # Automatic WhatsApp notification on cart addition
    notify_cart_added(request.user, product, request=request)

    return respond(True, f'{product.name} added to cart.')


@login_required
def cart_view(request):
    if request.user.is_staff:
        return redirect('dashboard')
    items = _cart_items(request.user)
    setting = StoreSetting.get_settings()
    subtotal = sum(i.subtotal for i in items)
    delivery_charge = setting.calculate_delivery_charge(subtotal) if items else 0
    gst_amount = setting.calculate_gst(subtotal) if items else 0
    total = subtotal + delivery_charge + gst_amount
    return render(request, 'products/cart.html', {
        'items': items,
        'subtotal': subtotal,
        'delivery_charge': delivery_charge,
        'gst_amount': gst_amount,
        'total': total,
        'store_settings': setting,
    })


@login_required
@require_POST
def update_cart(request, pk):
    item = get_object_or_404(CartItem, product_id=pk, user=request.user)
    try:
        qty = int(request.POST.get('quantity', 1))
    except ValueError:
        qty = 1

    stock = item.product.stock
    if qty < 1 or stock == 0:
        item.delete()
    else:
        if qty > stock:
            qty = stock
            messages.warning(request, f'Only {stock} available for {item.product.name}.')
        item.quantity = qty
        item.save(update_fields=['quantity'])
    return redirect('cart')


@login_required
@require_POST
def remove_from_cart(request, pk):
    CartItem.objects.filter(product_id=pk, user=request.user).delete()
    messages.info(request, 'Item removed from cart.')
    return redirect('cart')


@login_required
def checkout(request):
    if request.user.is_staff:
        return redirect('dashboard')

    items = _cart_items(request.user)
    if not items:
        messages.info(request, 'Your cart is empty.')
        return redirect('cart')

    setting = StoreSetting.get_settings()
    subtotal = sum(i.subtotal for i in items)
    delivery_charge = setting.calculate_delivery_charge(subtotal)
    gst_amount = setting.calculate_gst(subtotal)
    total = subtotal + delivery_charge + gst_amount

    form = DeliveryForm(
        request.POST or None,
        initial={'full_name': request.user.get_full_name()},
    )

    if request.method == 'POST' and form.is_valid():
        payment_method = request.POST.get('payment_method', 'Google Pay / UPI')
        user_ref = request.POST.get('transaction_ref', '').strip()
        txn_id = user_ref if user_ref else f"NYRA-UPI-{uuid.uuid4().hex[:10].upper()}"

        try:
            with transaction.atomic():
                order_ids = []
                cart_list = list(_cart_items(request.user))
                for idx, item in enumerate(cart_list):
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    if not product.status:
                        raise ValueError(f'{product.name} is no longer available.')
                    
                    if product.has_sizes and item.size:
                        try:
                            size_obj = ProductSize.objects.select_for_update().get(product=product, size=item.size)
                            if size_obj.stock < item.quantity:
                                raise ValueError(f'{product.name} (Size {item.size}) only has {size_obj.stock} left.')
                            size_obj.stock -= item.quantity
                            size_obj.save(update_fields=['stock'])
                        except ProductSize.DoesNotExist:
                            pass
                    elif product.stock < item.quantity:
                        raise ValueError(
                            f'{product.name} is no longer available in the quantity you selected.'
                        )

                    # Assign order-level delivery charge and GST to the first item for clear single ledger
                    item_delivery = delivery_charge if idx == 0 else 0
                    item_gst = gst_amount if idx == 0 else 0

                    order = Order.objects.create(
                        user=request.user,
                        product=product,
                        product_name=product.name,
                        size=item.size,
                        color=item.color,
                        unit_price=product.price,
                        quantity=item.quantity,
                        delivery_charge=item_delivery,
                        gst_amount=item_gst,
                        payment_method=payment_method,
                        payment_status='Paid Online',
                        transaction_id=txn_id,
                        **form.cleaned_data,
                    )
                    product.stock = max(0, product.stock - item.quantity)
                    product.save(update_fields=['stock', 'updated_at'])
                    order_ids.append(order.pk)
                CartItem.objects.filter(user=request.user).delete()

                # Notify admin of new bulk order
                AdminNotification.objects.create(
                    notification_type='new_order',
                    title=f"New Paid Cart Order ({len(order_ids)} items)",
                    message=f"{form.cleaned_data['full_name']} placed a multi-item order totaling ₹{total} (Subtotal: ₹{subtotal} + Delivery: ₹{delivery_charge} + GST: ₹{gst_amount}) via {payment_method}.",
                    link=f"/products/orders/"
                )
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('cart')

        request.session['last_order_ids'] = order_ids

        # Trigger automated WhatsApp confirmation for the placed order
        created_orders = list(Order.objects.filter(pk__in=order_ids))
        if created_orders:
            notify_order_placed(created_orders, request=request)

        return redirect('checkout_success')

    return render(request, 'products/checkout.html', {
        'items': items,
        'subtotal': subtotal,
        'delivery_charge': delivery_charge,
        'gst_amount': gst_amount,
        'total': total,
        'form': form,
        'store_settings': setting,
    })


@login_required
def checkout_success(request):
    ids = request.session.get('last_order_ids', [])
    orders = Order.objects.filter(pk__in=ids, user=request.user)
    if not orders:
        return redirect('my_orders')
    total = sum(o.total for o in orders)
    return render(request, 'products/checkout_success.html', {'orders': orders, 'total': total})


# -------------------------------------------------------------
# POLICIES (Returns, Exchanges, Shipping, Privacy)
# -------------------------------------------------------------
def policies_view(request):
    tab = request.GET.get('tab', 'return')
    return render(request, 'products/policies.html', {'active_tab': tab})


# -------------------------------------------------------------
# ACTIVITY TRACKING & ADMIN NOTIFICATIONS (Lingering & Session)
# -------------------------------------------------------------
@csrf_exempt
def track_activity(request):
    """
    Receives beacon when user lingers on a product (>30s) or browses site for >3 minutes.
    Creates AdminNotification for high purchase intent.
    Never tracks staff / admin users.
    """
    if request.user.is_authenticated and request.user.is_staff:
        return JsonResponse({'status': 'ignored_staff'})

    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST

        event_type = data.get('event_type')
        product_id = data.get('product_id')
        seconds = int(data.get('seconds', 30))

        user_label = "Visitor (Guest)"
        if request.user.is_authenticated:
            user_label = request.user.get_full_name() or request.user.username

        # 1. Product Lingering Alert (>1 minute)
        if event_type == 'product_lingering' and product_id:
            try:
                prod = Product.objects.get(pk=product_id)
                title = f"High Purchase Intent: {prod.name}"
                time_str = "1 minute" if seconds >= 60 else f"{seconds} seconds"
                msg = f"{user_label} has been intently examining {prod.name} (SKU: {prod.sku}, ₹{prod.price}) for over {time_str}."

                # Avoid duplicate notifications within 10 minutes for the same product and user
                cutoff = timezone.now() - timezone.timedelta(minutes=10)
                exists = AdminNotification.objects.filter(
                    title=title,
                    created_at__gte=cutoff
                ).exists()

                if not exists:
                    AdminNotification.objects.create(
                        notification_type='product_intent',
                        title=title,
                        message=msg,
                        link=f"/products/products/{prod.pk}/view/"
                    )

                # Automatic WhatsApp notification on product lingering for identified user
                if request.user.is_authenticated:
                    notify_product_intent(request.user, prod, request=request)

                return JsonResponse({'status': 'ok', 'logged': True})
            except Product.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Product not found'}, status=404)

        # 2. Long Session Alert (>3 minutes)
        elif event_type == 'long_session':
            mins = max(1, seconds // 60)
            title = f"Extended Site Session: {user_label}"
            msg = f"{user_label} has been actively browsing the NYRA collection for over {mins} minutes ({seconds}s)."

            cutoff = timezone.now() - timezone.timedelta(minutes=15)
            exists = AdminNotification.objects.filter(
                title=title,
                created_at__gte=cutoff
            ).exists()

            if not exists:
                AdminNotification.objects.create(
                    notification_type='long_visit',
                    title=title,
                    message=msg,
                    link="/products/dashboard/"
                )
            return JsonResponse({'status': 'ok', 'logged': True})

    return JsonResponse({'status': 'ignored'})


@admin_required
@csrf_exempt
def mark_notification_read(request, pk):
    notif = get_object_or_404(AdminNotification, pk=pk)
    notif.is_read = True
    notif.save(update_fields=['is_read'])
    unread_count = AdminNotification.objects.filter(is_read=False).count()
    return JsonResponse({
        'status': 'ok',
        'unread_count': unread_count,
        'id': notif.pk,
        'title': notif.title,
        'message': notif.message,
        'link': notif.link or '',
        'type': notif.notification_type,
        'created_at': notif.created_at.strftime('%d %b %Y, %I:%M %p')
    })


@admin_required
@require_POST
def mark_all_notifications_read(request):
    AdminNotification.objects.filter(is_read=False).update(is_read=True)
    messages.success(request, 'All notifications marked as read.')
    return redirect(request.META.get('HTTP_REFERER', 'admin_notifications'))


@admin_required
def admin_notifications_view(request):
    filter_type = request.GET.get('type', 'all')
    notifications = AdminNotification.objects.all()

    total_count = notifications.count()
    unread_count = notifications.filter(is_read=False).count()
    orders_count = notifications.filter(notification_type='new_order').count()
    intent_count = notifications.filter(notification_type__in=['product_intent', 'long_visit']).count()
    cart_count = notifications.filter(notification_type='cart_abandoned').count()

    if filter_type == 'unread':
        notifications = notifications.filter(is_read=False)
    elif filter_type == 'orders':
        notifications = notifications.filter(notification_type='new_order')
    elif filter_type == 'intent':
        notifications = notifications.filter(notification_type__in=['product_intent', 'long_visit'])
    elif filter_type == 'cart':
        notifications = notifications.filter(notification_type='cart_abandoned')

    return render(request, 'products/notifications.html', {
        'notifications': notifications,
        'filter_type': filter_type,
        'total_count': total_count,
        'unread_count': unread_count,
        'orders_count': orders_count,
        'intent_count': intent_count,
        'cart_count': cart_count,
    })


@admin_required
@require_POST
def delete_notification(request, pk):
    notif = get_object_or_404(AdminNotification, pk=pk)
    notif.delete()
    messages.success(request, 'Notification deleted.')
    return redirect(request.META.get('HTTP_REFERER', 'admin_notifications'))


@admin_required
@require_POST
def clear_all_read_notifications(request):
    deleted_count, _ = AdminNotification.objects.filter(is_read=True).delete()
    messages.success(request, f'Cleared {deleted_count} read notification(s).')
    return redirect('admin_notifications')


# -------------------------------------------------------------
# ABOUT & CONTACT PAGES
# -------------------------------------------------------------
def about_view(request):
    return render(request, 'products/about.html')


def contact_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        message = request.POST.get('message', '').strip()
        if name and email and message:
            messages.success(request, f'Thank you {name}! We have received your message and will get back to you soon.')
        else:
            messages.error(request, 'Please fill in all fields.')
        return redirect('contact')
    return render(request, 'products/contact.html')
