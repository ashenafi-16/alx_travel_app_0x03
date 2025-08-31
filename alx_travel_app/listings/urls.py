from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ListingViewSet, 
    BookingViewSet, 
    PaymentViewSet,
    PaymentInitView, 
    PaymentVerifyView,
    chapa_webhook
)

router = DefaultRouter()
router.register(r'listings', ListingViewSet)
router.register(r'bookings', BookingViewSet)
router.register(r'payments', PaymentViewSet)

urlpatterns = [
    path('', include(router.urls)), 
    path("payment/init/", PaymentInitView.as_view(), name="payment-init"),
    path("payment/verify/<str:transaction_id>/", PaymentVerifyView.as_view(), name="payment-verify"),
    path("payment/webhook/", chapa_webhook, name="payment-webhook"),
]
