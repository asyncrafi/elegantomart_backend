from django.urls import path
from . import views

urlpatterns = [
    # Auth & Profile (matches Flutter Endpoints)
    path("auth/login", views.auth_login, name="mart_auth_login"),
    path("auth/signup-request", views.auth_signup_request, name="mart_auth_signup_request"),
    path("auth/verify-signup-otp", views.auth_verify_signup_otp, name="mart_auth_verify_signup_otp"),
    path("users/registration", views.auth_register, name="mart_auth_register"),
    path("auth/verify-pin", views.auth_verify_pin, name="mart_verify_pin"),
    path("auth/set-pin", views.auth_set_pin, name="mart_set_pin"),
    path("auth/forget-password/<str:email>", views.auth_forget_password, name="mart_forget_password"),
    path("auth/verify_reset_password_otp/<str:email>/<str:otp>", views.auth_verify_otp, name="mart_verify_otp"),
    path("auth/reset-password", views.auth_reset_password, name="mart_reset_password"),
    path("users/get_me", views.get_me, name="mart_get_me"),
    path("users/update", views.update_user, name="mart_update_user"),

    # Catalog: Products, Shops, Offers
    path("products/", views.products_api, name="mart_products"),
    path("products/<str:product_id>/", views.product_detail_api, name="mart_product_detail"),
    path("shops/", views.shops_api, name="mart_shops"),
    path("shops/<str:shop_id>/", views.shop_detail_api, name="mart_shop_detail"),
    path("offers/", views.offers_api, name="mart_offers"),

    # Wishlist & Cart
    path("wishlist/", views.wishlist_list, name="mart_wishlist"),
    path("wishlist/toggle/", views.wishlist_toggle, name="mart_wishlist_toggle"),
    path("cart/", views.cart_list, name="mart_cart"),
    path("cart/add/", views.cart_add, name="mart_cart_add"),
    path("cart/clear/", views.cart_clear, name="mart_cart_clear"),
    path("cart/<int:item_id>/", views.cart_item_detail, name="mart_cart_item_detail"),

    # Orders
    path("orders/", views.orders_api, name="mart_orders"),
    path("orders/<str:order_id>/", views.order_detail_api, name="mart_order_detail"),
    path("orders/<str:order_id>/status/", views.order_status_api, name="mart_order_status"),

    # Supervisor
    path("supervisor/agents/", views.supervisor_agents_api, name="mart_supervisor_agents"),
    path("supervisor/dashboard/", views.supervisor_dashboard_api, name="mart_supervisor_dashboard"),

    # Transporter
    path("transporter/deliveries/", views.transporter_deliveries_api, name="mart_transporter_deliveries"),
    path("transporter/deliveries/<path:delivery_id>/<str:action>/", views.transporter_delivery_action_api, name="mart_transporter_delivery_action"),
    path("transporter/kyc/", views.transporter_kyc_api, name="mart_transporter_kyc"),

    # Wallet
    path("wallet/", views.wallet_detail_api, name="mart_wallet"),
    path("wallet/withdraw/", views.wallet_withdraw_api, name="mart_wallet_withdraw"),

    # Admin Dashboard
    path("admin/overview/", views.admin_overview_api, name="mart_admin_overview"),
    path("admin/users/", views.admin_users_api, name="mart_admin_users"),
    path("admin/users/<str:user_id>/", views.admin_user_detail_api, name="mart_admin_user_detail"),
]
