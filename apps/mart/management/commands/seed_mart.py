from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.mart.models import (
    ManagedAgent,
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

User = get_user_model()


class Command(BaseCommand):
    help = "Seed ElegantoMart database with realistic multi-role data."

    def handle(self, *args, **options):
        # 1. Demo Users (one per role + default user)
        demo_users = [
            ("agent@elegantomart.ng", "Rahim Ahmed", UserRole.AGENT, "+234 801 234 5678", "Kano"),
            ("wholesaler@elegantomart.ng", "Tech World Ltd.", UserRole.WHOLESALER, "+234 802 987 6543", "Lagos"),
            ("supervisor@elegantomart.ng", "Ibrahim Musa", UserRole.SUPERVISOR, "+234 803 111 2233", "Kano"),
            ("transporter@elegantomart.ng", "Sadiq Bello", UserRole.TRANSPORTER, "+234 805 555 7788", "Lagos"),
        ]
        users_by_role = {}
        for email, full_name, role, phone, territory in demo_users:
            user, created = User.objects.get_or_create(
                username=email,
                defaults={"email": email, "first_name": full_name.split()[0]},
            )
            if created:
                user.set_password("password123")
                user.save()
            UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    "full_name": full_name,
                    "phone": phone,
                    "role": role,
                    "pin_code": "1351",
                    "territory": territory,
                    "address": f"{territory} Market, Nigeria",
                    "avatar": "assets/images/avatar_sarah.png",
                },
            )
            users_by_role[role] = user

        # 2. Wholesaler Shops
        shops_data = [
            {
                "id": "SHOP-101",
                "owner": users_by_role[UserRole.WHOLESALER],
                "name": "Tech World Ltd.",
                "business_category": "Electronics & Accessories",
                "address": "Block B, Shop 14, Alaba Int Market, Ojo, Lagos",
                "phone": "+234 802 987 6543",
                "email": "sales@techworld.ng",
                "banner_url": "https://images.unsplash.com/photo-1542744094-24638eff58bb?w=600",
                "avatar_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=200",
                "rating": 4.9,
                "total_sales": 2840,
                "is_verified": True,
                "cac_number": "RC-1492039",
                "product_count": 142,
                "pending_orders_count": 6,
                "total_payout_amount": 384500,
                "is_online": True,
            },
            {
                "id": "SHOP-102",
                "owner": users_by_role[UserRole.WHOLESALER],
                "name": "Tech Fashion Hub .",
                "business_category": "Fabrics & Ready-to-Wear",
                "address": "45 Lagos Island Way, Balogun Market, Lagos",
                "phone": "+234 803 456 7890",
                "email": "orders@techfashionhub.ng",
                "banner_url": "https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=600",
                "avatar_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=200",
                "rating": 4.8,
                "total_sales": 1980,
                "is_verified": True,
                "cac_number": "RC-2901847",
                "product_count": 88,
                "pending_orders_count": 4,
                "total_payout_amount": 250000,
                "is_online": True,
            },
        ]
        shops = {}
        for sd in shops_data:
            shop, _ = WholesalerShop.objects.update_or_create(id=sd["id"], defaults=sd)
            shops[sd["id"]] = shop

        # 3. Products & Price Tiers
        products_data = [
            {
                "id": "PROD-001",
                "name": "Wireless Bluetooth Earbuds",
                "category": "Electronics",
                "image_url": "assets/images/prod_earbuds.png",
                "min_order_qty": 50,
                "stock": 350,
                "wholesaler": shops["SHOP-101"],
                "rating": 4.8,
                "rating_count": 42,
                "description": "Wireless Bluetooth Earbuds with deep stereo sound, active noise reduction, and smart touch control.",
                "tiers": [(50, 100, 450), (101, 500, 420), (501, 9999, 390)],
            },
            {
                "id": "PROD-002",
                "name": "Women's Casual T-Shirt",
                "category": "Fashion",
                "image_url": "assets/images/prod_tshirt.png",
                "min_order_qty": 100,
                "stock": 500,
                "wholesaler": shops["SHOP-102"],
                "rating": 4.9,
                "rating_count": 95,
                "description": "100% premium soft cotton plain tees, high quality stitching, ready for resale and printing.",
                "tiers": [(100, 250, 450), (251, 500, 420), (501, 9999, 400)],
            },
            {
                "id": "PROD-003",
                "name": "Premium Backpack",
                "category": "Home & Living",
                "image_url": "assets/images/prod_backpack.png",
                "min_order_qty": 50,
                "stock": 220,
                "wholesaler": shops["SHOP-101"],
                "rating": 4.7,
                "rating_count": 38,
                "description": "Water resistant multi-compartment travel and business backpack with laptop sleeve.",
                "tiers": [(50, 100, 450), (101, 300, 410), (301, 9999, 380)],
            },
            {
                "id": "PROD-004",
                "name": "Men's Casual T-Shirt",
                "category": "Fashion",
                "image_url": "assets/images/prod_tshirt.png",
                "min_order_qty": 100,
                "stock": 450,
                "wholesaler": shops["SHOP-102"],
                "rating": 4.6,
                "rating_count": 64,
                "description": "Breathable casual cotton t-shirts in multiple standard wholesale bundles.",
                "tiers": [(100, 250, 450), (251, 500, 420), (501, 9999, 400)],
            },
        ]
        seeded_products = []
        for pd in products_data:
            tiers = pd.pop("tiers")
            prod, _ = Product.objects.update_or_create(id=pd["id"], defaults=pd)
            ProductPriceTier.objects.filter(product=prod).delete()
            for min_q, max_q, price in tiers:
                ProductPriceTier.objects.create(product=prod, min_qty=min_q, max_qty=max_q, price=price)
            seeded_products.append(prod)

        # 4. Default Wishlist for demo agent
        for p in seeded_products[:2]:
            WishlistItem.objects.get_or_create(user=users_by_role[UserRole.AGENT], product=p)

        # 5. Offers
        offer, _ = Offer.objects.update_or_create(
            id="OFFER-001",
            defaults={
                "wholesaler": shops["SHOP-101"],
                "title": "Summer Fashion & Tech Sale",
                "description": "Special wholesale discount on bulk orders above 50 pieces.",
                "discount_type": "percentage",
                "discount_value": 20,
                "start_date": "10 November",
                "end_date": "16 November",
                "is_active": True,
            },
        )
        offer.products.set(seeded_products[:2])

        # 6. Orders
        orders_data = [
            {
                "id": "ORD-8921",
                "order_number": "#ORD-8921",
                "date": "22 Nov 2026, 10:15 AM",
                "status": "In Transit",
                "total_amount": 325000,
                "wholesaler": shops["SHOP-101"],
                "wholesaler_name": "Tech World Ltd.",
                "agent": users_by_role[UserRole.AGENT],
                "agent_name": "Rahim Ahmed",
                "delivery_address": "Shop 42, Sabon Gari Market, Kano",
                "transporter_name": "Sadiq Bello",
                "transporter_phone": "+234 805 555 7788",
                "transporter_vehicle": "Bajaj Boxer • EKY-489-LK",
                "estimated_delivery": "24 Nov 2026",
                "items": [
                    ("PROD-001", "Wireless Bluetooth Earbuds", 50, 450, 22500, "assets/images/prod_earbuds.png"),
                ],
                "steps": [
                    ("Order Placed", "Order submitted by agent", "22 Nov, 10:15 AM", True, False),
                    ("Confirmed", "Wholesaler confirmed stock", "22 Nov, 11:00 AM", True, False),
                    ("In Transit", "Picked up by transporter", "22 Nov, 02:30 PM", True, True),
                    ("Delivered", "Awaiting confirmation", "Pending", False, False),
                ],
            },
            {
                "id": "ORD-8918",
                "order_number": "#ORD-8918",
                "date": "20 Nov 2026, 04:00 PM",
                "status": "Pending",
                "total_amount": 45000,
                "wholesaler": shops["SHOP-102"],
                "wholesaler_name": "Tech Fashion Hub .",
                "agent": users_by_role[UserRole.AGENT],
                "agent_name": "Rahim Ahmed",
                "delivery_address": "Abuja Park, Abuja, Nigeria",
                "transporter_name": "Sadiq Bello",
                "transporter_phone": "+234 805 555 7788",
                "transporter_vehicle": "Mini Van • ABJ-201-XY",
                "estimated_delivery": "25 Nov 2026",
                "items": [
                    ("PROD-002", "Women's Casual T-Shirt", 100, 450, 45000, "assets/images/prod_tshirt.png"),
                ],
                "steps": [
                    ("Order Placed", "Order submitted by agent", "20 Nov, 04:00 PM", True, True),
                    ("Confirmed", "Awaiting wholesaler confirmation", "Pending", False, False),
                ],
            },
        ]
        for od in orders_data:
            items = od.pop("items")
            steps = od.pop("steps")
            order, _ = Order.objects.update_or_create(id=od["id"], defaults=od)
            OrderItem.objects.filter(order=order).delete()
            for pid, pname, qty, uprice, tprice, img in items:
                OrderItem.objects.create(
                    order=order,
                    product_id=pid,
                    product_name=pname,
                    quantity=qty,
                    unit_price=uprice,
                    total_price=tprice,
                    image_url=img,
                )
            OrderTrackingStep.objects.filter(order=order).delete()
            for idx, (title, desc, tm, comp, curr) in enumerate(steps):
                OrderTrackingStep.objects.create(
                    order=order,
                    title=title,
                    description=desc,
                    time=tm,
                    is_completed=comp,
                    is_current=curr,
                    sort_order=idx,
                )

        # 7. Managed Agents (for Supervisor)
        agents_data = [
            {
                "id": "AGT-1025",
                "name": "Rahim Ahmed",
                "phone": "+234 801 234 5678",
                "email": "rahim@example.com",
                "avatar_url": "assets/images/avatar_sarah.png",
                "territory": "Kano",
                "rank": 1,
                "target_volume": 500000,
                "current_volume": 385000,
                "completed_orders_count": 128,
                "commission_earned": 85500,
                "completion_rate": 98.4,
                "is_active": True,
            },
            {
                "id": "AGT-1026",
                "name": "Amina Bello",
                "phone": "+234 802 333 4444",
                "email": "amina@example.com",
                "avatar_url": "assets/images/avatar_sarah.png",
                "territory": "Lagos",
                "rank": 2,
                "target_volume": 400000,
                "current_volume": 295000,
                "completed_orders_count": 94,
                "commission_earned": 62000,
                "completion_rate": 96.2,
                "is_active": True,
            },
        ]
        for ad in agents_data:
            ManagedAgent.objects.update_or_create(id=ad["id"], defaults=ad)

        # 8. Transporter Deliveries
        deliveries_data = [
            {
                "id": "#ORD-1024",
                "delivery_id": "DLV-1024",
                "product_name": "Wireless Bluetooth Earbuds",
                "sku": "EBE-001",
                "quantity": 20,
                "product_subtitle": "Premium Wireless earbuds",
                "product_image": "assets/images/prod_earbuds.png",
                "supplier_name": "Eleganto MART",
                "supplier_id": "SUP-1001",
                "supplier_phone": "+2345000000",
                "agent_name": "Rahim Ahmed",
                "agent_id": "TRP-1024",
                "agent_phone": "+2345000000",
                "agent_location": "Kano, Nigeria",
                "pickup_location": "Lagos Market",
                "pickup_address": "Plot 12, Trade Fair Complex, Lagos, Nigeria",
                "delivery_location": "Abuja Park",
                "delivery_address": "Abuja Park, Abuja, Nigeria",
                "delivery_type": "Standard Delivery",
                "package_type": "Product Package",
                "distance": "12.5 km",
                "estimate_delivery": "35 mins",
                "fee": 4500,
                "payment_type": "Delivery Payment",
                "payment_status": "Pending",
                "status": "In Transit",
                "date": "05 May 2026",
                "estimated_date": "08 May 2026",
            },
            {
                "id": "#ORD-1025",
                "delivery_id": "DLV-1025",
                "product_name": "Women's Casual T-Shirt",
                "sku": "TSH-012",
                "quantity": 50,
                "product_subtitle": "100% Cotton Wholesale Pack",
                "product_image": "assets/images/prod_tshirt.png",
                "supplier_name": "Tech Fashion Hub .",
                "supplier_id": "SUP-1002",
                "supplier_phone": "+2348034567890",
                "agent_name": "Amina Bello",
                "agent_id": "AGT-1026",
                "agent_phone": "+2348023334444",
                "agent_location": "Lagos, Nigeria",
                "pickup_location": "Balogun Market",
                "pickup_address": "45 Lagos Island Way, Balogun Market, Lagos",
                "delivery_location": "Kano Depot",
                "delivery_address": "Sabon Gari Market, Kano, Nigeria",
                "delivery_type": "Express Delivery",
                "package_type": "Carton Box",
                "distance": "18.2 km",
                "estimate_delivery": "50 mins",
                "fee": 6500,
                "payment_type": "Delivery Payment",
                "payment_status": "Pending",
                "status": "New Request",
                "date": "06 May 2026",
                "estimated_date": "09 May 2026",
            },
        ]
        for dd in deliveries_data:
            TransporterDelivery.objects.update_or_create(id=dd["id"], defaults=dd)

        # 9. Transporter KYC
        TransporterKyc.objects.update_or_create(
            user=users_by_role[UserRole.TRANSPORTER],
            defaults={
                "nin": "2837 **** 9012",
                "driver_license": "LAG-092384-01 (Exp: 12/2027)",
                "lasdri_number": "LASDRI-2025-8819",
                "vehicle_type": "Bajaj Boxer 150 HD (Motorbike)",
                "vehicle_plate": "EKY-489-LK (Lagos Mainland)",
                "git_insurance": "Leadway Assurance (₦ 2M Coverage)",
                "guarantor_name": "Chief Babatunde Musa (Brother)",
                "guarantor_phone": "+234 802 345 6789 • Civil Servant",
                "is_verified": True,
            },
        )

        # 10. Wallets & Transactions
        wallets_seed = [
            (
                UserRole.AGENT,
                24933,
                8400,
                184500,
                [
                    ("TXN-001", "Order Commission #ORD-8921", "Today, 11:30 AM", 2450, True, "COMM-8921"),
                    ("TXN-002", "Instant Bank Withdrawal (GTBank)", "Yesterday, 4:15 PM", 15000, False, "WTH-4892"),
                    ("TXN-003", "Tier-2 Volume Bonus Milestone", "20 Nov 2026", 10000, True, "BONUS-NOV"),
                ],
            ),
            (
                UserRole.TRANSPORTER,
                42650,
                12000,
                342000,
                [
                    ("TRP-TXN-1", "Trip Settlement #TRP-8821", "Today, 2:45 PM", 4800, True, "SETTLE-8821"),
                    ("TRP-TXN-2", "Client Tip #TRP-8821", "Today, 2:45 PM", 500, True, "TIP-8821"),
                    ("TRP-TXN-3", "Instant Payout (Access Bank)", "Yesterday, 6:00 PM", 25000, False, "PAY-7712"),
                ],
            ),
            (
                UserRole.WHOLESALER,
                384500,
                45000,
                1250000,
                [
                    ("WHL-TXN-1", "Order Settlement #ORD-8921", "Today, 10:15 AM", 325000, True, "WHL-8921"),
                    ("WHL-TXN-2", "Bank Payout (Zenith Bank)", "Yesterday, 3:00 PM", 150000, False, "PAY-8801"),
                ],
            ),
        ]
        for role_key, avail, pend, earned, txns in wallets_seed:
            wallet, _ = Wallet.objects.update_or_create(
                role=role_key,
                defaults={
                    "available_balance": avail,
                    "pending_balance": pend,
                    "total_earned": earned,
                },
            )
            for tid, title, dt, amt, is_cr, ref in txns:
                WalletTransaction.objects.update_or_create(
                    id=tid,
                    defaults={
                        "wallet": wallet,
                        "title": title,
                        "date": dt,
                        "amount": amt,
                        "is_credit": is_cr,
                        "status": "Completed",
                        "reference": ref,
                    },
                )

        self.stdout.write(self.style.SUCCESS("ElegantoMart seed completed successfully!"))
