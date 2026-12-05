import json
import logging
import urllib.request
import urllib.error
from django.utils import timezone
from .models import StoreSetting, Order, WhatsAppMessageLog, AdminNotification

logger = logging.getLogger(__name__)


def normalize_phone_number(phone):
    """
    Cleans a phone number into international format for WhatsApp (e.g., 919847012345).
    """
    if not phone:
        return ''
    clean = ''.join(filter(str.isdigit, str(phone)))
    # For 10-digit Indian mobile numbers without country code
    if len(clean) == 10:
        clean = '91' + clean
    return clean


def get_user_whatsapp_phone(user):
    """
    Retrieves the customer's phone number from previous orders or user profile.
    """
    if not user or not user.is_authenticated:
        return None

    # Check direct attribute if any
    direct_phone = getattr(user, 'phone', None)
    if direct_phone:
        return normalize_phone_number(direct_phone)

    # Check last order placed by this user
    last_order = Order.objects.filter(user=user).exclude(phone='').order_by('-created_at').first()
    if last_order and last_order.phone:
        return normalize_phone_number(last_order.phone)

    return None


def send_automated_whatsapp(to_phone, recipient_name, message_type, message_text, request=None):
    """
    Sends an automated WhatsApp message to the customer from NYRA's WhatsApp channel.
    Supports:
    1. Meta WhatsApp Cloud API (official)
    2. UltraMsg API Gateway
    3. Custom Webhook Gateway
    4. Seamless fallbacks & AdminNotification logging
    """
    clean_phone = normalize_phone_number(to_phone)
    if not clean_phone:
        return {'success': False, 'reason': 'Invalid or missing phone number'}

    settings = StoreSetting.get_settings()
    if not settings.whatsapp_auto_notifications:
        return {'success': False, 'reason': 'Automated WhatsApp notifications are paused in settings'}

    provider = settings.whatsapp_api_provider
    token = settings.whatsapp_access_token.strip() if settings.whatsapp_access_token else ''
    phone_id = settings.whatsapp_phone_number_id.strip() if settings.whatsapp_phone_number_id else ''
    instance_id = settings.whatsapp_instance_id.strip() if settings.whatsapp_instance_id else ''

    status = 'simulated'
    response_payload = ''

    # 1. Meta WhatsApp Cloud API
    if provider == 'meta_cloud' and token and phone_id:
        url = f"https://graph.facebook.com/v18.0/{phone_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": clean_phone,
            "type": "text",
            "text": {
                "preview_url": True,
                "body": message_text
            }
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = response.read().decode('utf-8')
                status = 'sent'
                response_payload = res_body
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='ignore')
            logger.error(f"WhatsApp Cloud API error {e.code}: {err_body}")
            status = 'failed'
            response_payload = f"HTTP {e.code}: {err_body}"
        except Exception as e:
            logger.exception("WhatsApp API network error")
            status = 'failed'
            response_payload = str(e)

    # 2. UltraMsg Gateway
    elif provider == 'ultramsg' and token and instance_id:
        url = f"https://api.ultramsg.com/{instance_id}/messages/chat"
        payload = {
            "token": token,
            "to": clean_phone,
            "body": message_text
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = response.read().decode('utf-8')
                status = 'sent'
                response_payload = res_body
        except Exception as e:
            status = 'failed'
            response_payload = str(e)

    else:
        # Provider credentials not yet configured: simulated / automated queue mode
        status = 'queued'
        response_payload = 'Auto-generated message. Awaiting Meta WhatsApp Cloud API credentials in Store Settings.'

    # Record message log
    log_entry = WhatsAppMessageLog.objects.create(
        phone=clean_phone,
        recipient_name=recipient_name or '',
        message_type=message_type,
        message=message_text,
        status=status,
        response_payload=response_payload
    )

    # If API token is pending, also place a quick 1-click WhatsApp link in AdminNotification
    if status in ['queued', 'failed']:
        encoded_msg = urllib.parse.quote(message_text)
        wa_direct_link = f"https://wa.me/{clean_phone}?text={encoded_msg}"
        AdminNotification.objects.create(
            notification_type='new_order' if message_type == 'order_shipped' else 'cart_abandoned',
            title=f"Automated WhatsApp ({log_entry.get_message_type_display()})",
            message=f"Prepared for {recipient_name or clean_phone} ({clean_phone}). Tap to dispatch via WhatsApp.",
            link=wa_direct_link
        )

    return {'success': (status == 'sent'), 'status': status, 'log_id': log_entry.pk}


# ---------------------------------------------------------------------------
# Specific Triggers
# ---------------------------------------------------------------------------

def notify_order_placed(orders, request=None):
    """
    Trigger 1: When a customer places an order at checkout.
    Sends automatic order confirmation and delivery details to customer via WhatsApp.
    """
    if not orders:
        return False
    if not isinstance(orders, (list, tuple)) and not hasattr(orders, '__iter__'):
        orders = [orders]

    first_order = orders[0]
    clean_phone = normalize_phone_number(first_order.phone)
    if not clean_phone:
        return False

    customer_name = first_order.full_name or "Valued Customer"
    item_lines = []
    total_amount = sum(o.total for o in orders)
    for o in orders:
        sz_text = f" ({o.size})" if o.size else ""
        item_lines.append(f"• {o.product_name}{sz_text} × {o.quantity} (₹{o.total})")

    items_str = "\n".join(item_lines)
    order_ref = f"#NYRA-{first_order.pk}" if len(orders) == 1 else f"#{len(orders)} items"

    msg = (
        f"🎉 *NYRA Luxury Boutique — Order Confirmed!*\n\n"
        f"Hello {customer_name},\n"
        f"Thank you for your order with NYRA! We have successfully received your payment and order details.\n\n"
        f"🛍️ *Order Details ({order_ref}):*\n"
        f"{items_str}\n\n"
        f"💰 *Total Paid:* ₹{total_amount}\n"
        f"📍 *Shipping To:* {first_order.address}, {first_order.city} - {first_order.pincode}\n"
        f"💳 *Payment Method:* {first_order.payment_method} ({first_order.payment_status})\n\n"
        f"Our boutique team is preparing your handcrafted pieces. You will receive another WhatsApp update as soon as your parcel is handed over to our express courier partner! ✨\n\n"
        f"Need custom styling assistance or help? Simply reply right here to this WhatsApp chat.\n\n"
        f"Warm regards,\n"
        f"Team NYRA"
    )

    return send_automated_whatsapp(
        to_phone=clean_phone,
        recipient_name=customer_name,
        message_type='order_placed',
        message_text=msg,
        request=request
    )


def notify_order_shipped(order, request=None):
    """
    Trigger 1: When admin updates order status to 'shipped'.
    Sends automatic dispatch and delivery confirmation to customer.
    """
    clean_phone = normalize_phone_number(order.phone)
    if not clean_phone:
        return False

    customer_name = order.full_name or "Valued Customer"
    msg = (
        f"🚚 *NYRA Luxury Boutique — Order Shipped!*\n\n"
        f"Hello {customer_name},\n"
        f"Great news! Your order *#NYRA-{order.pk}* for *{order.product_name}* has been packed and handed over to our express courier partner.\n\n"
        f"📦 *Order Details:*\n"
        f"• Item: {order.product_name}\n"
        f"• Total Paid: ₹{order.total}\n"
        f"• Delivery Address: {order.address}, {order.city} - {order.pincode}\n\n"
        f"For any queries regarding your shipment, feel free to reply directly to this chat.\n\n"
        f"Thank you for choosing *NYRA*! ✨"
    )

    return send_automated_whatsapp(
        to_phone=clean_phone,
        recipient_name=customer_name,
        message_type='order_shipped',
        message_text=msg,
        request=request
    )


def notify_cart_added(user, product, request=None):
    """
    Trigger 2: When an identified customer adds a product to their cart.
    Sends automated reminder reservation alert.
    """
    phone = get_user_whatsapp_phone(user)
    if not phone:
        return False

    # Avoid duplicate messages within 3 hours for the same user and product
    cutoff = timezone.now() - timezone.timedelta(hours=3)
    already_sent = WhatsAppMessageLog.objects.filter(
        phone=phone,
        message_type='cart_added',
        created_at__gte=cutoff
    ).exists()

    if already_sent:
        return False

    customer_name = user.get_full_name() or user.username
    cart_url = request.build_absolute_uri('/cart/') if request else "https://nyra.com/cart/"

    msg = (
        f"🛍️ *NYRA Luxury Boutique — Item Reserved*\n\n"
        f"Hello {customer_name},\n"
        f"You just added *{product.name}* (₹{product.price}) to your NYRA shopping bag.\n\n"
        f"Because our pieces are handcrafted and in limited boutique quantities, your selection has been reserved for you for a limited time.\n\n"
        f"👉 Complete your order securely here:\n{cart_url}\n\n"
        f"Need custom sizing or help? Reply to this message anytime! ✨"
    )

    return send_automated_whatsapp(
        to_phone=phone,
        recipient_name=customer_name,
        message_type='cart_added',
        message_text=msg,
        request=request
    )


def notify_product_intent(user, product, request=None):
    """
    Trigger 3: When an identified customer spends extended time (>1 minute / 60 seconds) intently examining a product.
    Sends automated personal shopping assistance invitation.
    """
    phone = get_user_whatsapp_phone(user)
    if not phone:
        return False

    # Strict cooldown: only 1 intent notification every 6 hours per user/product
    cutoff = timezone.now() - timezone.timedelta(hours=6)
    already_sent = WhatsAppMessageLog.objects.filter(
        phone=phone,
        message_type='product_intent',
        created_at__gte=cutoff
    ).exists()

    if already_sent:
        return False

    customer_name = user.get_full_name() or user.username
    prod_url = request.build_absolute_uri(product.get_absolute_url()) if request else f"https://nyra.com/products/{product.pk}/"

    msg = (
        f"✨ *NYRA Boutique Exclusive*\n\n"
        f"Hello {customer_name},\n"
        f"We noticed you were admiring our *{product.name}* (₹{product.price}).\n\n"
        f"Our styling team is available to assist you with fabric quality, draping details, size recommendations, and express dispatch.\n\n"
        f"View details: {prod_url}\n\n"
        f"Feel free to reply right here with any questions! 🌿"
    )

    return send_automated_whatsapp(
        to_phone=phone,
        recipient_name=customer_name,
        message_type='product_intent',
        message_text=msg,
        request=request
    )
