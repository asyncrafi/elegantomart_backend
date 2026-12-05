from apps.mart.models import (
    CartItem,
    ManagedAgent,
    Offer,
    Order,
    Product,
    TransporterDelivery,
    TransporterKyc,
    UserProfile,
    Wallet,
    WholesalerShop,
)


def serialize_user(user):
    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.first_name or user.username or "Eleganto User",
            "role": "agent",
        },
    )
    return {
        "_id": str(user.id),
        "fullName": profile.full_name,
        "email": user.email or user.username,
        "phone": profile.phone,
        "avatar": profile.avatar,
        "role": profile.role,
        "address": profile.address,
        "territory": profile.territory,
        "dob": profile.dob,
        "rank": profile.rank,
        "isVerified": profile.is_verified,
        "createdAt": profile.created_at.isoformat() if profile.created_at else None,
    }


def serialize_wholesaler(shop: WholesalerShop):
    return {
        "id": shop.id,
        "name": shop.name,
        "businessCategory": shop.business_category,
        "address": shop.address,
        "phone": shop.phone,
        "email": shop.email,
        "bannerUrl": shop.banner_url,
        "avatarUrl": shop.avatar_url,
        "rating": shop.rating,
        "totalSales": shop.total_sales,
        "isVerified": shop.is_verified,
        "cacNumber": shop.cac_number,
        "productCount": shop.product_count,
        "pendingOrdersCount": shop.pending_orders_count,
        "totalPayoutAmount": shop.total_payout_amount,
        "isOnline": shop.is_online,
    }


def serialize_product(product: Product):
    return {
        "id": product.id,
        "name": product.name,
        "category": product.category,
        "imageUrl": product.image_url,
        "stock": product.stock,
        "minOrderQty": product.min_order_qty,
        "priceTiers": [
            {"minQty": t.min_qty, "maxQty": t.max_qty, "price": t.price}
            for t in product.price_tiers.all()
        ],
        "rating": product.rating,
        "ratingCount": product.rating_count,
        "wholesalerId": product.wholesaler_id,
        "wholesalerName": product.wholesaler.name,
        "wholesalerAddress": product.wholesaler.address,
        "description": product.description,
        "unit": product.unit,
        "isPublished": product.is_published,
    }


def serialize_offer(offer: Offer):
    return {
        "id": offer.id,
        "wholesalerId": offer.wholesaler_id,
        "wholesalerName": offer.wholesaler.name,
        "title": offer.title,
        "description": offer.description,
        "discountType": offer.discount_type,
        "discountValue": offer.discount_value,
        "startDate": offer.start_date,
        "endDate": offer.end_date,
        "isActive": offer.is_active,
        "productIds": list(offer.products.values_list("id", flat=True)),
        "products": [serialize_product(p) for p in offer.products.all()],
    }


def serialize_cart_item(item: CartItem):
    return {
        "id": item.id,
        "product": serialize_product(item.product),
        "quantity": item.quantity,
        "location": item.location,
    }


def serialize_order(order: Order):
    return {
        "id": order.id,
        "orderNumber": order.order_number,
        "date": order.date,
        "status": order.status,
        "totalAmount": order.total_amount,
        "wholesalerName": order.wholesaler_name,
        "agentName": order.agent_name,
        "deliveryAddress": order.delivery_address,
        "items": [
            {
                "productId": it.product_id,
                "productName": it.product_name,
                "quantity": it.quantity,
                "unitPrice": it.unit_price,
                "totalPrice": it.total_price,
                "imageUrl": it.image_url,
            }
            for it in order.items.all()
        ],
        "trackingSteps": [
            {
                "title": st.title,
                "description": st.description,
                "time": st.time,
                "isCompleted": st.is_completed,
                "isCurrent": st.is_current,
            }
            for st in order.tracking_steps.all()
        ],
        "transporterName": order.transporter_name,
        "transporterPhone": order.transporter_phone,
        "transporterVehicle": order.transporter_vehicle,
        "estimatedDelivery": order.estimated_delivery,
    }


def serialize_agent(agent: ManagedAgent):
    return {
        "id": agent.id,
        "name": agent.name,
        "phone": agent.phone,
        "email": agent.email,
        "avatarUrl": agent.avatar_url,
        "territory": agent.territory,
        "rank": agent.rank,
        "targetVolume": agent.target_volume,
        "currentVolume": agent.current_volume,
        "completedOrdersCount": agent.completed_orders_count,
        "commissionEarned": agent.commission_earned,
        "completionRate": agent.completion_rate,
        "isActive": agent.is_active,
    }


def serialize_delivery(d: TransporterDelivery):
    return {
        "id": d.id,
        "deliveryId": d.delivery_id,
        "productName": d.product_name,
        "sku": d.sku,
        "quantity": d.quantity,
        "productSubtitle": d.product_subtitle,
        "productImage": d.product_image,
        "supplierName": d.supplier_name,
        "supplierId": d.supplier_id,
        "supplierPhone": d.supplier_phone,
        "agentName": d.agent_name,
        "agentId": d.agent_id,
        "agentPhone": d.agent_phone,
        "agentLocation": d.agent_location,
        "pickupLocation": d.pickup_location,
        "pickupAddress": d.pickup_address,
        "deliveryLocation": d.delivery_location,
        "deliveryAddress": d.delivery_address,
        "deliveryType": d.delivery_type,
        "packageType": d.package_type,
        "distance": d.distance,
        "estimateDelivery": d.estimate_delivery,
        "fee": d.fee,
        "paymentType": d.payment_type,
        "paymentStatus": d.payment_status,
        "status": d.status,
        "date": d.date,
        "estimatedDate": d.estimated_date,
    }


def serialize_kyc(kyc: TransporterKyc):
    return {
        "nin": kyc.nin,
        "driverLicense": kyc.driver_license,
        "lasdriNumber": kyc.lasdri_number,
        "vehicleType": kyc.vehicle_type,
        "vehiclePlate": kyc.vehicle_plate,
        "gitInsurance": kyc.git_insurance,
        "guarantorName": kyc.guarantor_name,
        "guarantorPhone": kyc.guarantor_phone,
        "isVerified": kyc.is_verified,
    }


def serialize_wallet(wallet: Wallet):
    return {
        "availableBalance": wallet.available_balance,
        "pendingBalance": wallet.pending_balance,
        "totalEarned": wallet.total_earned,
        "transactions": [
            {
                "id": t.id,
                "title": t.title,
                "date": t.date,
                "amount": t.amount,
                "isCredit": t.is_credit,
                "status": t.status,
                "reference": t.reference,
            }
            for t in wallet.transactions.order_by("-created_at")
        ],
    }
