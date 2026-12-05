from django.contrib import admin

from .models import (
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
    Wallet,
    WalletTransaction,
    WholesalerShop,
    WishlistItem,
)

for model in [
    UserProfile,
    MartToken,
    WholesalerShop,
    Product,
    ProductPriceTier,
    Offer,
    WishlistItem,
    CartItem,
    Order,
    OrderItem,
    OrderTrackingStep,
    ManagedAgent,
    TransporterDelivery,
    TransporterKyc,
    Wallet,
    WalletTransaction,
]:
    admin.site.register(model)
