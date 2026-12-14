import json
from decimal import Decimal, InvalidOperation

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction

from .models import Order, MpesaTransaction, OrderStatusHistory


@csrf_exempt
def mpesa_callback(request):

    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)

        callback = data["Body"]["stkCallback"]
        checkout_id = callback["CheckoutRequestID"]
        result_code = str(callback["ResultCode"])
        description = callback.get("ResultDesc", "")

        with transaction.atomic():

            payment = MpesaTransaction.objects.select_for_update().get(
                checkout_request_id=checkout_id
            )

            # Ignore duplicate callbacks.
            if payment.status == MpesaTransaction.Status.SUCCESS:
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

            payment.result_code = result_code
            payment.result_description = description
            payment.callback_data = data

            if result_code == "0":

                metadata = callback["CallbackMetadata"]["Item"]

                items = {
                    item["Name"]: item.get("Value")
                    for item in metadata
                }

                receipt = items.get("MpesaReceiptNumber")
                amount = items.get("Amount")

                if not receipt or amount is None:
                    raise ValueError("Missing payment confirmation details.")

                if Decimal(str(amount)) != payment.amount:
                    raise ValueError("Payment amount mismatch.")

                payment.mpesa_receipt_number = str(receipt)
                payment.status = MpesaTransaction.Status.SUCCESS

                order = Order.objects.select_for_update().get(
                    pk=payment.order_id
                )

                if order.payment_status != Order.PaymentStatus.PAID:
                    order.payment_status = Order.PaymentStatus.PAID

                    if order.status == Order.Status.PENDING:
                        previous_status = order.status
                        order.status = Order.Status.CONFIRMED

                        OrderStatusHistory.objects.create(
                            order=order,
                            previous_status=previous_status,
                            new_status=order.status,
                            note="Order confirmed after successful M-Pesa payment."
                        )

                    order.save()

            else:
                payment.status = MpesaTransaction.Status.FAILED

                order = Order.objects.select_for_update().get(
                    pk=payment.order_id
                )

                if order.payment_status != Order.PaymentStatus.PAID:
                    order.payment_status = Order.PaymentStatus.FAILED
                    order.save(update_fields=["payment_status", "updated_at"])

            payment.save()

        return JsonResponse({
            "ResultCode": 0,
            "ResultDesc": "Accepted"
        })

    except (KeyError, ValueError, InvalidOperation,
            MpesaTransaction.DoesNotExist, Order.DoesNotExist):
        return JsonResponse({
            "ResultCode": 1,
            "ResultDesc": "Payment callback could not be processed."
        })