import requests
from django.conf import settings
from django.db import transaction

from decimal import Decimal

from orders.models import Order, MpesaTransaction


def get_mpesa_access_token():
    url = f"{settings.MPESA_BASE_URL}/oauth/v1/generate"

    response = requests.get(
        url,
        params={"grant_type": "client_credentials"},
        auth=(
            settings.MPESA_CONSUMER_KEY,
            settings.MPESA_CONSUMER_SECRET
        ),
        timeout=30
    )

    response.raise_for_status()
    return response.json()["access_token"]

import base64
from datetime import datetime
from django.conf import settings


def initiate_stk_push(phone_number, amount, order_number):
    access_token = get_mpesa_access_token()

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    shortcode = settings.MPESA_SHORTCODE
    passkey = settings.MPESA_PASSKEY

    password = base64.b64encode(
        f"{shortcode}{passkey}{timestamp}".encode()
    ).decode()

    url = f"{settings.MPESA_BASE_URL}/mpesa/stkpush/v1/processrequest"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": str(order_number),
        "TransactionDesc": f"JuiceFlow Order {order_number}",
    }

    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()
    return response.json()

def pay_order_with_mpesa(order, phone_number):
    if order.payment_method != Order.PaymentMethod.MPESA:
        raise ValueError("This order is not an M-Pesa order.")

    if order.payment_status == Order.PaymentStatus.PAID:
        raise ValueError("This order has already been paid.")

    if order.total_amount <= 0:
        raise ValueError("Invalid payment amount.")

    response = initiate_stk_push(
        phone_number=phone_number,
        amount=order.total_amount,
        order_number=order.order_number
    )

    if response.get("ResponseCode") != "0":
        raise ValueError(
            response.get("ResponseDescription", "STK Push failed.")
        )

    MpesaTransaction.objects.create(
        order=order,
        merchant_request_id=response.get("MerchantRequestID", ""),
        checkout_request_id=response["CheckoutRequestID"],
        amount=Decimal(str(order.total_amount)),
        phone_number=phone_number,
        status=MpesaTransaction.Status.INITIATED
    )

    return response