from django.shortcuts import render
from rest_framework import viewsets
from .models import Listing, Booking
from .serializers import ListingSerializer, BookingSerializer
import os
import requests
from rest_framework.response import Response
from rest_framework.decorators import api_view
from .models import Payment

class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer



CHAPA_SECRET_KEY = os.environ.get("CHAPA_SECRET_KEY")
CHAPA_INIT_URL = "https://api.chapa.co/v1/transaction/initialize"

@api_view(['POST'])
def initiate_payment(request):
    data = request.data
    booking_ref = data.get("booking_reference")
    amount = data.get("amount")

    payment = Payment.objects.create(
        booking_reference=booking_ref,
        amount=amount,
        status="Pending"
    )

    payload = {
        "amount": amount,
        "currency": "ETB",
        "email": data.get("email"),
        "first_name": data.get("first_name"),
        "last_name": data.get("last_name"),
        "tx_ref": booking_ref,
        "callback_url": "http://yourdomain.com/api/verify_payment/"
    }

    headers = {"Authorization": f"Bearer {CHAPA_SECRET_KEY}"}
    response = requests.post(CHAPA_INIT_URL, json=payload, headers=headers)
    result = response.json()

    payment.transaction_id = result.get("data", {}).get("id")
    payment.save()

    return Response(result)

CHAPA_VERIFY_URL = "https://api.chapa.co/v1/transaction/verify/"

@api_view(['GET'])
def verify_payment(request, tx_ref):
    payment = Payment.objects.get(booking_reference=tx_ref)
    headers = {"Authorization": f"Bearer {CHAPA_SECRET_KEY}"}
    response = requests.get(f"{CHAPA_VERIFY_URL}{payment.transaction_id}", headers=headers)
    result = response.json()

    status = result.get("data", {}).get("status")
    payment.status = "Completed" if status == "success" else "Failed"
    payment.save()

    return Response(result)

