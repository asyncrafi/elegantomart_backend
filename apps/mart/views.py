import uuid
from datetime import datetime
from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.mart.models import (
    CartItem,
    ManagedAgent,
    MartToken,
    Offer,
    Order,
    OrderItem,
    OrderTrackingStep,
    Product,
    ProductPriceTier,
    TransporterDelivery,
    TransporterKyc,
    UserProfile,
    UserRole,
    Wallet,
    WalletTransaction,
    WholesalerShop,
    WishlistItem,
)
from apps.mart.serializers import (
    serialize_agent,
    serialize_cart_item,
    serialize_delivery,
    serialize_kyc,
    serialize_offer,
    serialize_order,
    serialize_product,
    serialize_user,
    serialize_wallet,
    serialize_wholesaler,
)

User = get_user_model()


def ok(data=None, message="Success", http_status=status.HTTP_200_OK):
    return Response({"success": True, "message": message, "data": data}, status=http_status)


def err(message="Something went wrong", http_status=status.HTTP_400_BAD_REQUEST):
    return Response({"success": False, "message": message, "data": None}, status=http_status)


def _active_user(request):
    if request.user and request.user.is_authenticated:
        return request.user
    role = request.headers.get("X-Role") or request.query_params.get("role") or UserRole.AGENT
    profile = UserProfile.objects.filter(role=role).select_related("user").first()
    if profile:
        return profile.user
    return User.objects.first()


# ---------------------------------------------------------------------------
# Auth & User Profile
# ---------------------------------------------------------------------------

@api_view(["POST"])
@permission_classes([AllowAny])
def auth_login(request):
    email = (request.data.get("email") or request.data.get("phone") or "").strip()
    password = request.data.get("password") or ""
    pin = str(request.data.get("pin") or "").strip()
    role = request.data.get("role") or UserRole.AGENT

    if not email and not pin:
        return err("Email/phone or PIN is required.", status.HTTP_400_BAD_REQUEST)

    user = None
    if email:
        user = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).first()
        if not user:
            prof = UserProfile.objects.filter(phone=email).select_related("user").first()
            user = prof.user if prof else None
        if not user:
            return err("No account found with that email or phone.", status.HTTP_401_UNAUTHORIZED)
    elif pin:
        prof = UserProfile.objects.filter(role=role, pin_code=pin).select_related("user").first()
        if not prof:
            prof = UserProfile.objects.filter(pin_code=pin).select_related("user").first()
        if not prof:
            return err("Invalid PIN.", status.HTTP_401_UNAUTHORIZED)
        user = prof.user

    profile, _ = UserProfile.objects.get_or_create(user=user)
    if pin and profile.pin_code != pin:
        return err("Incorrect PIN.", status.HTTP_401_UNAUTHORIZED)

    if password and user.has_usable_password() and not user.check_password(password):
        if profile.pin_code != password:
            return err("Incorrect password.", status.HTTP_401_UNAUTHORIZED)

    if role and profile.role != role:
        profile.role = role
        profile.save(update_fields=["role"])

    token = MartToken.issue_for_user(user)
    return ok(
        {"accessToken": token.key, "user": serialize_user(user)},
        message="Logged in successfully",
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_signup_request(request):
    email = (request.data.get("email") or "").strip()
    if not email:
        return err("Email is required.")
    if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
        return err("An account with this email already exists.", status.HTTP_409_CONFLICT)
    return ok({"email": email, "otpSent": True}, message="Verification OTP sent")


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_verify_signup_otp(request):
    otp_clean = str(request.data.get("otp") or "").strip()
    if otp_clean != "000000":
        return err("Invalid OTP. Please enter 000000.", status.HTTP_400_BAD_REQUEST)

    email = (request.data.get("email") or "").strip()
    full_name = (request.data.get("fullName") or request.data.get("full_name") or "New User").strip()
    phone = (request.data.get("phone") or "").strip()
    password = request.data.get("password") or "password123"
    role = request.data.get("role") or UserRole.AGENT

    if not email:
        return err("Email is required.")
    if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
        return err("An account with this email already exists.", status.HTTP_409_CONFLICT)

    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=full_name.split()[0] if full_name else "User",
    )
    UserProfile.objects.create(
        user=user,
        full_name=full_name,
        phone=phone or "+234 800 000 0000",
        role=role,
        avatar=None,
    )
    token = MartToken.issue_for_user(user)
    return ok(
        {"accessToken": token.key, "user": serialize_user(user)},
        message="OTP verified and account created",
        http_status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_register(request):
    email = (request.data.get("email") or "").strip()
    full_name = (request.data.get("fullName") or request.data.get("full_name") or "New User").strip()
    phone = (request.data.get("phone") or "").strip()
    password = request.data.get("password") or "password123"
    role = request.data.get("role") or UserRole.AGENT

    if not email:
        email = f"user_{uuid.uuid4().hex[:6]}@elegantomart.ng"

    if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
        return err("An account with this email already exists.", status.HTTP_409_CONFLICT)

    user = User.objects.create_user(username=email, email=email, password=password, first_name=full_name.split()[0])
    UserProfile.objects.create(
        user=user,
        full_name=full_name,
        phone=phone or "+234 800 000 0000",
        role=role,
        avatar=None,
    )
    token = MartToken.issue_for_user(user)
    return ok(
        {"accessToken": token.key, "user": serialize_user(user)},
        message="Registration successful",
        http_status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_verify_pin(request):
    pin = str(request.data.get("pin") or "").strip()
    email = (request.data.get("email") or "").strip()
    role = request.data.get("role") or UserRole.AGENT

    user = None
    if email:
        user = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).first()
    if user is None:
        prof = UserProfile.objects.filter(role=role).select_related("user").first()
        user = prof.user if prof else User.objects.first()

    if not user:
        return err("User not found.", status.HTTP_404_NOT_FOUND)

    profile, _ = UserProfile.objects.get_or_create(user=user)
    if pin and profile.pin_code and pin != profile.pin_code and pin != "1351":
        return err("Invalid PIN.", status.HTTP_401_UNAUTHORIZED)

    if role and profile.role != role:
        profile.role = role
        profile.save(update_fields=["role"])

    token = MartToken.issue_for_user(user)
    return ok({"accessToken": token.key, "user": serialize_user(user)}, message="PIN verified")


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_set_pin(request):
    email = (request.data.get("email") or "").strip()
    user = None
    if email:
        user = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).first()
        if not user:
            prof = UserProfile.objects.filter(phone=email).select_related("user").first()
            user = prof.user if prof else None
    if not user:
        user = _active_user(request)
    if not user:
        return err("User not found.", status.HTTP_404_NOT_FOUND)
    pin = str(request.data.get("pin") or "").strip()
    if len(pin) < 4:
        return err("PIN must be at least 4 digits.")
    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.pin_code = pin
    profile.save(update_fields=["pin_code"])
    token = MartToken.issue_for_user(user)
    return ok({"pinSet": True, "accessToken": token.key, "user": serialize_user(user)}, message="PIN updated successfully")


@api_view(["GET"])
@permission_classes([AllowAny])
def auth_forget_password(request, email):
    return ok({"email": email, "otp": "000000"}, message="OTP sent to your email")


@api_view(["GET"])
@permission_classes([AllowAny])
def auth_verify_otp(request, email, otp):
    otp_clean = str(otp).strip()
    if otp_clean != "000000":
        return err("Invalid OTP. Please enter 000000.", status.HTTP_400_BAD_REQUEST)
    user = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).first()
    if not user:
        prof = UserProfile.objects.filter(phone=email).select_related("user").first()
        user = prof.user if prof else User.objects.first()
    if not user:
        return err("User not found.", status.HTTP_404_NOT_FOUND)
    token = MartToken.issue_for_user(user)
    return ok(token.key, message="OTP verified successfully")


@api_view(["POST"])
def auth_reset_password(request):
    user = _active_user(request)
    new_pw = request.data.get("newPassword") or request.data.get("password")
    if user and new_pw:
        user.set_password(new_pw)
        user.save()
    return ok(None, message="Password reset successfully")


@api_view(["GET"])
def get_me(request):
    user = _active_user(request)
    if not user:
        return err("Not authenticated.", status.HTTP_401_UNAUTHORIZED)
    return ok(serialize_user(user))


@api_view(["PATCH"])
def update_user(request):
    user = _active_user(request)
    if not user:
        return err("Not authenticated.", status.HTTP_401_UNAUTHORIZED)
    profile, _ = UserProfile.objects.get_or_create(user=user)
    for req_key, attr in [
        ("fullName", "full_name"),
        ("phone", "phone"),
        ("role", "role"),
        ("address", "address"),
        ("territory", "territory"),
        ("dob", "dob"),
    ]:
        if req_key in request.data and request.data[req_key] is not None:
            setattr(profile, attr, request.data[req_key])
    if "email" in request.data and request.data["email"]:
        user.email = request.data["email"]
        user.save(update_fields=["email"])
    profile.save()
    return ok(serialize_user(user), message="Profile updated successfully")


# ---------------------------------------------------------------------------
# Products, Shops & Offers
# ---------------------------------------------------------------------------

@api_view(["GET", "POST"])
def products_api(request):
    if request.method == "GET":
        qs = Product.objects.select_related("wholesaler").prefetch_related("price_tiers").all()
        category = request.query_params.get("category")
        wholesaler_id = request.query_params.get("wholesalerId")
        search = request.query_params.get("q")
        if category and category.lower() != "all":
            qs = qs.filter(category__iexact=category)
        if wholesaler_id:
            qs = qs.filter(wholesaler_id=wholesaler_id)
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(category__icontains=search))
        return ok([serialize_product(p) for p in qs.order_by("-created_at")])

    data = request.data
    shop_id = data.get("wholesalerId") or "SHOP-101"
    shop = WholesalerShop.objects.filter(id=shop_id).first() or WholesalerShop.objects.first()
    if not shop:
        return err("Wholesaler shop not found.")

    prod_id = data.get("id") or f"PROD-{uuid.uuid4().hex[:5].upper()}"
    product = Product.objects.create(
        id=prod_id,
        name=data.get("name", "New Product"),
        category=data.get("category", "Electronics"),
        image_url=data.get("imageUrl", "assets/images/prod_earbuds.png"),
        stock=int(data.get("stock", 100)),
        min_order_qty=int(data.get("minOrderQty", 10)),
        wholesaler=shop,
        description=data.get("description", ""),
        unit=data.get("unit", "Piece"),
        is_published=bool(data.get("isPublished", True)),
    )
    tiers = data.get("priceTiers") or [{"minQty": product.min_order_qty, "maxQty": 9999, "price": float(data.get("price", 450))}]
    for t in tiers:
        ProductPriceTier.objects.create(
            product=product,
            min_qty=int(t.get("minQty", 1)),
            max_qty=int(t.get("maxQty", 9999)),
            price=float(t.get("price", 450)),
        )
    return ok(serialize_product(product), message="Product created", http_status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
def product_detail_api(request, product_id):
    product = Product.objects.select_related("wholesaler").prefetch_related("price_tiers").filter(id=product_id).first()
    if not product:
        return err("Product not found.", status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        return ok(serialize_product(product))

    if request.method == "DELETE":
        product.delete()
        return ok(None, message="Product deleted")

    for req_key, attr in [
        ("name", "name"),
        ("category", "category"),
        ("imageUrl", "image_url"),
        ("stock", "stock"),
        ("minOrderQty", "min_order_qty"),
        ("description", "description"),
        ("unit", "unit"),
        ("isPublished", "is_published"),
    ]:
        if req_key in request.data:
            setattr(product, attr, request.data[req_key])
    product.save()
    return ok(serialize_product(product), message="Product updated")


@api_view(["GET"])
def shops_api(request):
    shops = WholesalerShop.objects.all()
    return ok([serialize_wholesaler(s) for s in shops])


@api_view(["GET", "PATCH"])
def shop_detail_api(request, shop_id):
    shop = WholesalerShop.objects.filter(id=shop_id).first() if shop_id != "me" else WholesalerShop.objects.first()
    if not shop:
        return err("Shop not found.", status.HTTP_404_NOT_FOUND)
    if request.method == "GET":
        return ok(serialize_wholesaler(shop))

    for req_key, attr in [
        ("name", "name"),
        ("businessCategory", "business_category"),
        ("address", "address"),
        ("phone", "phone"),
        ("email", "email"),
        ("cacNumber", "cac_number"),
        ("isOnline", "is_online"),
    ]:
        if req_key in request.data:
            setattr(shop, attr, request.data[req_key])
    shop.save()
    return ok(serialize_wholesaler(shop), message="Shop updated")


@api_view(["GET", "POST"])
def offers_api(request):
    if request.method == "GET":
        qs = Offer.objects.select_related("wholesaler").prefetch_related("products__price_tiers", "products__wholesaler").all()
        return ok([serialize_offer(o) for o in qs.order_by("-created_at")])

    data = request.data
    shop = WholesalerShop.objects.filter(id=data.get("wholesalerId") or "SHOP-101").first() or WholesalerShop.objects.first()
    if not shop:
        return err("Wholesaler shop not found.")
    offer = Offer.objects.create(
        id=f"OFFER-{uuid.uuid4().hex[:5].upper()}",
        wholesaler=shop,
        title=data.get("title", "Special Wholesale Offer"),
        description=data.get("description", ""),
        discount_type=data.get("discountType", "percentage"),
        discount_value=float(data.get("discountValue", 20)),
        start_date=data.get("startDate", "10 November"),
        end_date=data.get("endDate", "16 November"),
        is_active=True,
    )
    prod_ids = data.get("productIds") or []
    if prod_ids:
        offer.products.set(Product.objects.filter(id__in=prod_ids))
    return ok(serialize_offer(offer), message="Offer created", http_status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# Wishlist & Cart
# ---------------------------------------------------------------------------

@api_view(["GET"])
def wishlist_list(request):
    user = _active_user(request)
    items = WishlistItem.objects.filter(user=user).select_related("product__wholesaler").prefetch_related("product__price_tiers")
    return ok([serialize_product(w.product) for w in items])


@api_view(["POST"])
def wishlist_toggle(request):
    user = _active_user(request)
    product_id = request.data.get("productId")
    product = Product.objects.filter(id=product_id).first()
    if not product:
        return err("Product not found.", status.HTTP_404_NOT_FOUND)
    existing = WishlistItem.objects.filter(user=user, product=product).first()
    if existing:
        existing.delete()
        liked = False
    else:
        WishlistItem.objects.create(user=user, product=product)
        liked = True
    items = WishlistItem.objects.filter(user=user).select_related("product__wholesaler").prefetch_related("product__price_tiers")
    return ok({"liked": liked, "items": [serialize_product(w.product) for w in items]})


@api_view(["GET"])
def cart_list(request):
    user = _active_user(request)
    items = CartItem.objects.filter(user=user).select_related("product__wholesaler").prefetch_related("product__price_tiers")
    return ok([serialize_cart_item(i) for i in items])


@api_view(["POST"])
def cart_add(request):
    user = _active_user(request)
    product_id = request.data.get("productId")
    qty = int(request.data.get("quantity", 50))
    location = request.data.get("location", "Kano")
    product = Product.objects.filter(id=product_id).first()
    if not product:
        return err("Product not found.", status.HTTP_404_NOT_FOUND)
    item, created = CartItem.objects.get_or_create(
        user=user,
        product=product,
        location=location,
        defaults={"quantity": qty},
    )
    if not created:
        item.quantity += qty
        item.save(update_fields=["quantity"])
    items = CartItem.objects.filter(user=user).select_related("product__wholesaler").prefetch_related("product__price_tiers")
    return ok([serialize_cart_item(i) for i in items], message="Added to cart")


@api_view(["PATCH", "DELETE"])
def cart_item_detail(request, item_id):
    user = _active_user(request)
    item = CartItem.objects.filter(id=item_id, user=user).first()
    if not item:
        return err("Cart item not found.", status.HTTP_404_NOT_FOUND)
    if request.method == "DELETE":
        item.delete()
    else:
        qty = int(request.data.get("quantity", item.quantity))
        if qty <= 0:
            item.delete()
        else:
            item.quantity = qty
            item.save(update_fields=["quantity"])
    items = CartItem.objects.filter(user=user).select_related("product__wholesaler").prefetch_related("product__price_tiers")
    return ok([serialize_cart_item(i) for i in items])


@api_view(["POST"])
def cart_clear(request):
    user = _active_user(request)
    CartItem.objects.filter(user=user).delete()
    return ok([], message="Cart cleared")


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------

@api_view(["GET", "POST"])
def orders_api(request):
    if request.method == "GET":
        qs = Order.objects.prefetch_related("items", "tracking_steps").order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter and status_filter.lower() != "all":
            qs = qs.filter(status__iexact=status_filter)
        return ok([serialize_order(o) for o in qs])

    user = _active_user(request)
    profile = getattr(user, "mart_profile", None)
    data = request.data
    raw_items = data.get("items") or []
    if not raw_items:
        cart_items = CartItem.objects.filter(user=user).select_related("product__wholesaler").prefetch_related("product__price_tiers")
        for ci in cart_items:
            unit_price = ci.product.price_tiers.first().price if ci.product.price_tiers.exists() else 450
            raw_items.append({
                "productId": ci.product.id,
                "productName": ci.product.name,
                "quantity": ci.quantity,
                "unitPrice": unit_price,
                "totalPrice": unit_price * ci.quantity,
                "imageUrl": ci.product.image_url,
            })

    total = float(data.get("totalAmount") or sum(float(i.get("totalPrice", 0)) for i in raw_items) or 45000)
    ord_code = f"ORD-{uuid.uuid4().hex[:4].upper()}"
    now_str = datetime.now().strftime("%d %b %Y, %I:%M %p")
    shop = WholesalerShop.objects.first()

    order = Order.objects.create(
        id=ord_code,
        order_number=f"#{ord_code}",
        date=now_str,
        status="Pending",
        total_amount=total,
        wholesaler=shop,
        wholesaler_name=data.get("wholesalerName") or (shop.name if shop else "Tech World Ltd."),
        agent=user,
        agent_name=profile.full_name if profile else "Rahim Ahmed",
        delivery_address=data.get("deliveryAddress") or "Abuja Park, Abuja, Nigeria",
        transporter_name="Sadiq Bello",
        transporter_phone="+234 805 555 7788",
        transporter_vehicle="Bajaj Boxer • EKY-489-LK",
        estimated_delivery="28 Nov 2026",
        payment_method=data.get("paymentMethod") or "Wallet",
        payment_status="Paid",
    )
    for it in raw_items:
        OrderItem.objects.create(
            order=order,
            product_id=it.get("productId", "PROD-001"),
            product_name=it.get("productName", "Wholesale Product"),
            quantity=int(it.get("quantity", 50)),
            unit_price=float(it.get("unitPrice", 450)),
            total_price=float(it.get("totalPrice", 22500)),
            image_url=it.get("imageUrl", "assets/images/prod_earbuds.png"),
        )
    OrderTrackingStep.objects.create(
        order=order,
        title="Order Placed",
        description="Order submitted by agent",
        time=now_str,
        is_completed=True,
        is_current=True,
        sort_order=0,
    )
    CartItem.objects.filter(user=user).delete()
    return ok(serialize_order(order), message="Order placed successfully", http_status=status.HTTP_201_CREATED)


@api_view(["GET"])
def order_detail_api(request, order_id):
    order = Order.objects.prefetch_related("items", "tracking_steps").filter(id=order_id).first()
    if not order:
        return err("Order not found.", status.HTTP_404_NOT_FOUND)
    return ok(serialize_order(order))


@api_view(["PATCH"])
def order_status_api(request, order_id):
    order = Order.objects.prefetch_related("items", "tracking_steps").filter(id=order_id).first()
    if not order:
        return err("Order not found.", status.HTTP_404_NOT_FOUND)
    new_status = request.data.get("status")
    if new_status:
        order.status = new_status
        order.save(update_fields=["status"])
    return ok(serialize_order(order), message="Order status updated")


# ---------------------------------------------------------------------------
# Supervisor
# ---------------------------------------------------------------------------

@api_view(["GET"])
def supervisor_agents_api(request):
    agents = ManagedAgent.objects.all().order_by("rank")
    return ok([serialize_agent(a) for a in agents])


@api_view(["GET"])
def supervisor_dashboard_api(request):
    return ok({
        "totalAgents": ManagedAgent.objects.count(),
        "totalOrders": Order.objects.count(),
        "activeDeliveries": TransporterDelivery.objects.filter(status="In Transit").count(),
        "totalRevenue": sum(o.total_amount for o in Order.objects.all()),
    })


# ---------------------------------------------------------------------------
# Transporter
# ---------------------------------------------------------------------------

@api_view(["GET"])
def transporter_deliveries_api(request):
    deliveries = TransporterDelivery.objects.all().order_by("-created_at")
    return ok([serialize_delivery(d) for d in deliveries])


@api_view(["POST"])
def transporter_delivery_action_api(request, delivery_id, action):
    delivery = TransporterDelivery.objects.filter(
        Q(id=delivery_id) | Q(delivery_id=delivery_id)
    ).first()
    if not delivery:
        return err("Delivery not found.", status.HTTP_404_NOT_FOUND)

    if action == "accept":
        delivery.status = "In Transit"
    elif action == "reject":
        delivery.status = "Cancelled"
    elif action == "confirm":
        delivery.status = "Delivered"
        delivery.payment_status = "Paid"
    else:
        return err("Invalid action.")
    delivery.save()
    return ok(serialize_delivery(delivery), message=f"Delivery {action}ed")


@api_view(["GET", "POST"])
def transporter_kyc_api(request):
    user = _active_user(request)
    kyc = TransporterKyc.objects.filter(user=user).first() or TransporterKyc.objects.first()
    if request.method == "GET":
        if not kyc:
            return err("KYC not found.", status.HTTP_404_NOT_FOUND)
        return ok(serialize_kyc(kyc))

    if not kyc:
        kyc = TransporterKyc(user=user)
    for req_key, attr in [
        ("nin", "nin"),
        ("driverLicense", "driver_license"),
        ("lasdriNumber", "lasdri_number"),
        ("vehicleType", "vehicle_type"),
        ("vehiclePlate", "vehicle_plate"),
        ("gitInsurance", "git_insurance"),
        ("guarantorName", "guarantor_name"),
        ("guarantorPhone", "guarantor_phone"),
    ]:
        if req_key in request.data:
            setattr(kyc, attr, request.data[req_key])
    kyc.save()
    return ok(serialize_kyc(kyc), message="KYC submitted successfully")


# ---------------------------------------------------------------------------
# Wallet
# ---------------------------------------------------------------------------

@api_view(["GET"])
def wallet_detail_api(request):
    user = _active_user(request)
    profile = getattr(user, "mart_profile", None)
    role = request.query_params.get("role") or (profile.role if profile else UserRole.AGENT)
    wallet = Wallet.objects.filter(role=role).prefetch_related("transactions").first() or Wallet.objects.first()
    if not wallet:
        wallet = Wallet.objects.create(role=role, available_balance=0, pending_balance=0, total_earned=0)
    return ok(serialize_wallet(wallet))


@api_view(["POST"])
def wallet_withdraw_api(request):
    user = _active_user(request)
    profile = getattr(user, "mart_profile", None)
    role = request.data.get("role") or (profile.role if profile else UserRole.AGENT)
    amount = float(request.data.get("amount") or 0)
    bank = request.data.get("bankName") or "Bank Account"
    wallet = Wallet.objects.filter(role=role).first() or Wallet.objects.first()
    if not wallet or amount <= 0 or amount > wallet.available_balance:
        return err("Insufficient wallet balance or invalid amount.")

    wallet.available_balance -= amount
    wallet.save(update_fields=["available_balance"])
    WalletTransaction.objects.create(
        id=f"TXN-{uuid.uuid4().hex[:5].upper()}",
        wallet=wallet,
        title=f"Withdrawal to {bank}",
        date=datetime.now().strftime("%d %b %Y, %I:%M %p"),
        amount=amount,
        is_credit=False,
        status="Completed",
        reference=f"WTH-{uuid.uuid4().hex[:4].upper()}",
    )
    return ok(serialize_wallet(wallet), message="Withdrawal request submitted")


# ---------------------------------------------------------------------------
# Admin Dashboard Endpoints (Aligned with eleganto_dashboard)
# ---------------------------------------------------------------------------

@api_view(["GET"])
def admin_overview_api(request):
    all_orders = Order.objects.prefetch_related("items", "tracking_steps").order_by("-created_at")
    all_deliveries = TransporterDelivery.objects.order_by("-created_at")
    profiles = UserProfile.objects.all()
    role_counts = {
        "agent": profiles.filter(role=UserRole.AGENT).count(),
        "wholesaler": profiles.filter(role=UserRole.WHOLESALER).count(),
        "supervisor": profiles.filter(role=UserRole.SUPERVISOR).count(),
        "transporter": profiles.filter(role=UserRole.TRANSPORTER).count(),
    }
    return ok({
        "stats": {
            "totalUsers": User.objects.count(),
            "totalShops": WholesalerShop.objects.count(),
            "totalProducts": Product.objects.count(),
            "totalOrders": all_orders.count(),
            "totalDeliveries": all_deliveries.count(),
            "totalOffers": Offer.objects.count(),
            "totalRevenue": sum(o.total_amount for o in all_orders),
            "roleCounts": role_counts,
        },
        "recentOrders": [serialize_order(o) for o in all_orders[:6]],
        "recentDeliveries": [serialize_delivery(d) for d in all_deliveries[:6]],
    })


@api_view(["GET", "POST"])
def admin_users_api(request):
    if request.method == "GET":
        role = request.query_params.get("role")
        qs = User.objects.select_related("mart_profile").order_by("-date_joined")
        if role and role.lower() != "all":
            qs = qs.filter(mart_profile__role=role)
        return ok([serialize_user(u) for u in qs])

    email = (request.data.get("email") or "").strip()
    full_name = (request.data.get("fullName") or "New User").strip()
    phone = (request.data.get("phone") or "+234 800 000 0000").strip()
    role = request.data.get("role") or UserRole.AGENT
    password = request.data.get("password") or "password123"

    if not email:
        return err("Email is required.")
    if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
        return err("User with this email already exists.", status.HTTP_409_CONFLICT)

    user = User.objects.create_user(username=email, email=email, password=password, first_name=full_name.split()[0])
    UserProfile.objects.create(
        user=user,
        full_name=full_name,
        phone=phone,
        role=role,
        territory=request.data.get("territory") or "Kano",
        avatar=None,
    )
    return ok(serialize_user(user), message="User created", http_status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
def admin_user_detail_api(request, user_id):
    user = User.objects.filter(id=user_id).first()
    if not user:
        return err("User not found.", status.HTTP_404_NOT_FOUND)
    if request.method == "DELETE":
        user.delete()
        return ok(None, message="User deleted")

    profile, _ = UserProfile.objects.get_or_create(user=user)
    for req_key, attr in [
        ("fullName", "full_name"),
        ("phone", "phone"),
        ("role", "role"),
        ("territory", "territory"),
        ("rank", "rank"),
        ("isVerified", "is_verified"),
    ]:
        if req_key in request.data:
            setattr(profile, attr, request.data[req_key])
    profile.save()
    return ok(serialize_user(user), message="User updated")
