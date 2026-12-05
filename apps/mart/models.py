import secrets
from django.conf import settings
from django.db import models


class UserRole(models.TextChoices):
    AGENT = "agent", "Agent"
    WHOLESALER = "wholesaler", "Shop / Wholesaler"
    SUPERVISOR = "supervisor", "Supervisor"
    TRANSPORTER = "transporter", "Transporter"


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mart_profile",
    )
    full_name = models.CharField(max_length=150, default="Rahim Ahmed")
    phone = models.CharField(max_length=40, blank=True, default="+234 801 234 5678")
    avatar = models.CharField(max_length=500, blank=True, null=True)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.AGENT)
    pin_code = models.CharField(max_length=10, default="1351")
    address = models.CharField(max_length=255, blank=True, default="Kano Market, Nigeria")
    territory = models.CharField(max_length=120, blank=True, default="Kano")
    dob = models.CharField(max_length=60, blank=True, default="15 August 2000")
    rank = models.CharField(max_length=40, blank=True, default="Silver")
    is_verified = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.role})"


class MartToken(models.Model):
    key = models.CharField(max_length=80, primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mart_tokens",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def issue_for_user(cls, user):
        token = cls.objects.filter(user=user).first()
        if token:
            return token
        return cls.objects.create(key=secrets.token_hex(24), user=user)


class WholesalerShop(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shops",
    )
    name = models.CharField(max_length=180)
    business_category = models.CharField(max_length=120)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=40)
    email = models.EmailField()
    banner_url = models.CharField(max_length=500, blank=True)
    avatar_url = models.CharField(max_length=500, blank=True)
    rating = models.FloatField(default=4.9)
    total_sales = models.IntegerField(default=0)
    is_verified = models.BooleanField(default=True)
    cac_number = models.CharField(max_length=80, blank=True)
    product_count = models.IntegerField(default=0)
    pending_orders_count = models.IntegerField(default=0)
    total_payout_amount = models.FloatField(default=0)
    is_online = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    name = models.CharField(max_length=180)
    category = models.CharField(max_length=80)
    image_url = models.CharField(max_length=500)
    stock = models.IntegerField(default=0)
    min_order_qty = models.IntegerField(default=1)
    rating = models.FloatField(default=4.8)
    rating_count = models.IntegerField(default=0)
    wholesaler = models.ForeignKey(
        WholesalerShop,
        on_delete=models.CASCADE,
        related_name="products",
    )
    description = models.TextField(blank=True)
    unit = models.CharField(max_length=40, default="Piece")
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ProductPriceTier(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="price_tiers")
    min_qty = models.IntegerField()
    max_qty = models.IntegerField()
    price = models.FloatField()

    class Meta:
        ordering = ["min_qty"]


class Offer(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    wholesaler = models.ForeignKey(WholesalerShop, on_delete=models.CASCADE, related_name="offers")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    discount_type = models.CharField(max_length=20, default="percentage")  # percentage | fixed
    discount_value = models.FloatField(default=20)
    start_date = models.CharField(max_length=40, default="10 November")
    end_date = models.CharField(max_length=40, default="16 November")
    is_active = models.BooleanField(default=True)
    products = models.ManyToManyField(Product, blank=True, related_name="offers")
    created_at = models.DateTimeField(auto_now_add=True)


class WishlistItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="wishlisted_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "product")]


class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="in_carts")
    quantity = models.IntegerField(default=50)
    location = models.CharField(max_length=80, default="Kano")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "product", "location")]


class Order(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    order_number = models.CharField(max_length=40)
    date = models.CharField(max_length=60)
    status = models.CharField(max_length=40, default="Pending")
    total_amount = models.FloatField(default=0)
    wholesaler = models.ForeignKey(
        WholesalerShop,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    wholesaler_name = models.CharField(max_length=180)
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agent_orders",
    )
    agent_name = models.CharField(max_length=150)
    delivery_address = models.CharField(max_length=255)
    transporter_name = models.CharField(max_length=150, blank=True)
    transporter_phone = models.CharField(max_length=40, blank=True)
    transporter_vehicle = models.CharField(max_length=120, blank=True)
    estimated_delivery = models.CharField(max_length=80, blank=True)
    payment_method = models.CharField(max_length=60, default="Wallet")
    payment_status = models.CharField(max_length=40, default="Paid")
    created_at = models.DateTimeField(auto_now_add=True)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product_id = models.CharField(max_length=40)
    product_name = models.CharField(max_length=180)
    quantity = models.IntegerField()
    unit_price = models.FloatField()
    total_price = models.FloatField()
    image_url = models.CharField(max_length=500)


class OrderTrackingStep(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="tracking_steps")
    title = models.CharField(max_length=80)
    description = models.CharField(max_length=255)
    time = models.CharField(max_length=60)
    is_completed = models.BooleanField(default=False)
    is_current = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]


class ManagedAgent(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=40)
    email = models.EmailField()
    avatar_url = models.CharField(max_length=500, blank=True)
    territory = models.CharField(max_length=120)
    rank = models.IntegerField(default=1)
    target_volume = models.FloatField(default=100000)
    current_volume = models.FloatField(default=0)
    completed_orders_count = models.IntegerField(default=0)
    commission_earned = models.FloatField(default=0)
    completion_rate = models.FloatField(default=98.4)
    is_active = models.BooleanField(default=True)


class TransporterDelivery(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    delivery_id = models.CharField(max_length=40)
    product_name = models.CharField(max_length=180)
    sku = models.CharField(max_length=60)
    quantity = models.IntegerField(default=1)
    product_subtitle = models.CharField(max_length=180, blank=True)
    product_image = models.CharField(max_length=500)
    supplier_name = models.CharField(max_length=180)
    supplier_id = models.CharField(max_length=40)
    supplier_phone = models.CharField(max_length=40)
    agent_name = models.CharField(max_length=150)
    agent_id = models.CharField(max_length=40)
    agent_phone = models.CharField(max_length=40)
    agent_location = models.CharField(max_length=120)
    pickup_location = models.CharField(max_length=120)
    pickup_address = models.CharField(max_length=255)
    delivery_location = models.CharField(max_length=120)
    delivery_address = models.CharField(max_length=255)
    delivery_type = models.CharField(max_length=80, default="Standard Delivery")
    package_type = models.CharField(max_length=80, default="Product Package")
    distance = models.CharField(max_length=40, default="N/A")
    estimate_delivery = models.CharField(max_length=40, default="N/A")
    fee = models.FloatField(default=0)
    payment_type = models.CharField(max_length=80, default="Delivery Payment")
    payment_status = models.CharField(max_length=40, default="Pending")
    status = models.CharField(max_length=40, default="New Request")
    date = models.CharField(max_length=60)
    estimated_date = models.CharField(max_length=60, default="08 May 2026")
    created_at = models.DateTimeField(auto_now_add=True)


class TransporterKyc(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transporter_kyc",
    )
    nin = models.CharField(max_length=60)
    driver_license = models.CharField(max_length=120)
    lasdri_number = models.CharField(max_length=80)
    vehicle_type = models.CharField(max_length=120)
    vehicle_plate = models.CharField(max_length=120)
    git_insurance = models.CharField(max_length=120)
    guarantor_name = models.CharField(max_length=150)
    guarantor_phone = models.CharField(max_length=80)
    is_verified = models.BooleanField(default=True)


class Wallet(models.Model):
    role = models.CharField(max_length=20, unique=True)
    available_balance = models.FloatField(default=0)
    pending_balance = models.FloatField(default=0)
    total_earned = models.FloatField(default=0)


class WalletTransaction(models.Model):
    id = models.CharField(max_length=40, primary_key=True)
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name="transactions")
    title = models.CharField(max_length=180)
    date = models.CharField(max_length=60)
    amount = models.FloatField(default=0)
    is_credit = models.BooleanField(default=True)
    status = models.CharField(max_length=40, default="Completed")
    reference = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)
