import requests
import logging
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.views import APIView
from django.conf import settings
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from .models import Listing, Booking, Payment
from .serializers import (
    ListingSerializer, 
    BookingSerializer, 
    PaymentSerializer,
    PaymentInitSerializer,
    PaymentVerifySerializer
)
from .tasks import send_payment_confirmation_email




# Set up logging
logger = logging.getLogger(__name__)

@api_view(['GET'])
def index(request):
    return Response({
        'message': 'Welcome to ALX Travel App API',
        'version': 'v1',
        'app': 'listings',
        'endpoints': {
            'listings': '/api/listings/',
            'bookings': '/api/bookings/',
            'payments': '/api/payment/init/',
            'swagger': '/swagger/',
            'admin': '/admin/'
        }
    })

class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(host=self.request.user)

    def get_queryset(self):
        queryset = Listing.objects.all()
        city = self.request.query_params.get('city')
        property_type = self.request.query_params.get('property_type')
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        available_only = self.request.query_params.get('available')

        if city:
            queryset = queryset.filter(city__icontains=city)
        if property_type:
            queryset = queryset.filter(property_type=property_type)
        if min_price:
            queryset = queryset.filter(price_per_night__gte=min_price)
        if max_price:
            queryset = queryset.filter(price_per_night__lte=max_price)
        if available_only == 'true':
            queryset = queryset.filter(is_available=True)

        return queryset

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def create(self, request, *args, **kwargs):
        """
        Override create method: 
        - save booking
        - Trigger Celery task to send  confirmation email
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = serializer.save() # creates booking objects

        # Trigger email task asynchronously
        send_booking_confirmation_email.delay(booking.id)

        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Payment.objects.filter(booking__guest=self.request.user)
        return Payment.objects.none()


class PaymentInitView(APIView):
    """
    Initialize payment for a booking
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    def post(self, request):
        logger.info(f"Payment initiation request received from user: {request.user}")
        
        serializer = PaymentInitSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(f"Invalid serializer data: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        booking_id = serializer.validated_data['booking_id']
        logger.info(f"Processing payment for booking: {booking_id}")
        
        try:
            booking = Booking.objects.get(id=booking_id)
            logger.info(f"Booking found: {booking.id}")
        except Booking.DoesNotExist:
            logger.warning(f"Booking not found: {booking_id}")
            return Response(
                {"error": "Booking not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if user is authenticated
        if not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required"}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Check if user owns the booking
        if request.user != booking.guest:
            return Response(
                {"error": "You can only initiate payment for your own bookings"}, 
                status=status.HTTP_403_FORBIDDEN
            )

        # Check if payment already exists
        existing_payment = Payment.objects.filter(booking=booking).first()
        if existing_payment and existing_payment.is_pending:
            return Response({
                "message": "Payment already initiated",
                "checkout_url": existing_payment.checkout_url,
                "transaction_id": existing_payment.transaction_id,
                "status": existing_payment.status,
            }, status=status.HTTP_200_OK)

        # Check if CHAPA_SECRET_KEY is configured
        if not hasattr(settings, 'CHAPA_SECRET_KEY') or not settings.CHAPA_SECRET_KEY:
            logger.error("CHAPA_SECRET_KEY not configured")
            return Response(
                {"error": "Payment service not configured"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        amount = booking.total_price
        
        # Validate amount is positive
        if amount <= 0:
            logger.error(f"Invalid amount for booking {booking.id}: {amount}")
            return Response(
                {"error": "Invalid booking amount"},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Create a shorter tx_ref that fits Chapa's 50 character limit
        timestamp = int(timezone.now().timestamp())
        chapa_tx_ref = f"chapa-{str(booking.id)[:8]}-{timestamp % 1000000}"
        
        # Ensure tx_ref doesn't exceed 50 characters
        if len(chapa_tx_ref) > 50:
            chapa_tx_ref = f"chapa-{timestamp % 100000000}"
        
        # Final validation to ensure we're within limits
        if len(chapa_tx_ref) > 50:
            chapa_tx_ref = f"chapa-{timestamp % 1000000}"
        
        # Log the generated tx_ref for debugging
        logger.info(f"Generated Chapa tx_ref: {chapa_tx_ref} (length: {len(chapa_tx_ref)})")

        # Validate payload before sending to Chapa
        def validate_chapa_payload(payload):
            """Validate payload meets Chapa API requirements"""
            errors = []
            
            # Check tx_ref length
            if len(payload.get("tx_ref", "")) > 50:
                errors.append("tx_ref exceeds 50 characters")
            
            # Check customization.title length
            title = payload.get("customization", {}).get("title", "")
            if len(title) > 16:
                errors.append("customization.title exceeds 16 characters")
            
            # Check customization.description length (if it has a limit)
            description = payload.get("customization", {}).get("description", "")
            if len(description) > 100:  # Assuming 100 char limit for description
                errors.append("customization.description exceeds 100 characters")
            
            return errors

        # Validate guest email exists
        if not booking.guest.email:
            logger.error(f"Guest {booking.guest.username} has no email address")
            return Response(
                {"error": "Guest email address is required for payment"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payload = {
            "amount": str(amount),
            "currency": "ETB",
            "email": booking.guest.email,
            "first_name": booking.guest.first_name or "Guest",
            "last_name": booking.guest.last_name or "User",
            "tx_ref": chapa_tx_ref,
            "callback_url": f"{request.build_absolute_uri('/')}api/payment/webhook/",
            "return_url": "http://localhost:5173/payment-success",
            "customization": {
                "title": "Travel Booking",  # Fixed: Must not exceed 16 characters
                "description": f"Booking {str(booking.id)[:8]}"  # Shortened description
            }
        }
        
        # Validate payload before sending
        validation_errors = validate_chapa_payload(payload)
        if validation_errors:
            logger.error(f"Payload validation failed: {validation_errors}")
            return Response(
                {"error": "Invalid payment payload", "details": validation_errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        headers = {
            "Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(
                "https://api.chapa.co/v1/transaction/initialize",
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"Chapa API error: {response.status_code} - {response.text}")
                return Response(
                    {"error": "Failed to initiate payment", "details": response.text},
                    status=status.HTTP_400_BAD_REQUEST
                )

            chapa_response = response.json()
            logger.info(f"Full Chapa API response: {chapa_response}")
            
            if chapa_response.get("status") != "success":
                logger.error(f"Chapa API returned error: {chapa_response}")
                
                # Extract specific validation errors if available
                error_details = chapa_response.get("message", {})
                if isinstance(error_details, dict):
                    validation_errors = []
                    for field, errors in error_details.items():
                        if isinstance(errors, list):
                            validation_errors.extend([f"{field}: {error}" for error in errors])
                        else:
                            validation_errors.append(f"{field}: {errors}")
                    
                    if validation_errors:
                        error_message = "Chapa validation errors: " + "; ".join(validation_errors)
                    else:
                        error_message = "Chapa API error"
                else:
                    error_message = str(error_details)
                
                return Response(
                    {
                        "error": "Failed to initiate payment", 
                        "details": error_message,
                        "chapa_response": chapa_response
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Create payment record
            # Log the Chapa response for debugging
            logger.info(f"Chapa response data: {chapa_response}")
            
            # Safely extract data from Chapa response
            data = chapa_response.get("data", {})
            if not data:
                logger.error(f"No data field in Chapa response: {chapa_response}")
                return Response(
                    {"error": "Invalid Chapa response format", "details": "Missing data field"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Extract transaction details safely
            transaction_id = data.get('tx_ref') or chapa_tx_ref  # Fallback to our tx_ref
            checkout_url = data.get('checkout_url')
            
            if not checkout_url:
                logger.error(f"No checkout_url in Chapa response data: {data}")
                return Response(
                    {"error": "Invalid Chapa response", "details": "Missing checkout_url"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            payment = Payment.objects.create(
                booking=booking,
                amount=amount,
                currency="ETB",
                chapa_tx_ref=chapa_tx_ref,
                transaction_id=transaction_id,
                checkout_url=checkout_url,
                status="PENDING"
            )

            logger.info(f"Payment initiated successfully for booking {booking.id}: {payment.transaction_id}")

            return Response({
                "message": "Payment initiated successfully",
                "checkout_url": payment.checkout_url,
                "transaction_id": payment.transaction_id,
                "status": payment.status,
                "amount": str(payment.amount),
                "currency": payment.currency
            }, status=status.HTTP_201_CREATED)

        except requests.exceptions.Timeout:
            logger.error("Chapa API timeout")
            return Response(
                {"error": "Payment service timeout"}, 
                status=status.HTTP_504_GATEWAY_TIMEOUT
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Chapa API request error: {str(e)}")
            return Response(
                {"error": "Payment service unavailable"}, 
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except Exception as e:
            logger.error(f"Unexpected error in payment initiation: {str(e)}")
            return Response(
                {"error": "Internal server error", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class PaymentVerifyView(APIView):
    """
    Verify payment status with Chapa
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, transaction_id):
        try:
            payment = Payment.objects.get(transaction_id=transaction_id)
        except Payment.DoesNotExist:
            return Response(
                {"error": "Payment not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if user is authenticated
        if not request.user.is_authenticated:
            return Response(
                {"error": "Authentication required"}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Check if user owns the payment
        if request.user != payment.booking.guest:
            return Response(
                {"error": "You can only verify your own payments"}, 
                status=status.HTTP_403_FORBIDDEN
            )

        if not hasattr(settings, 'CHAPA_SECRET_KEY') or not settings.CHAPA_SECRET_KEY:
            return Response(
                {"error": "Payment service not configured"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}

        try:
            response = requests.get(
                f"https://api.chapa.co/v1/transaction/verify/{transaction_id}",
                headers=headers,
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"Chapa verification error: {response.status_code} - {response.text}")
                return Response(
                    {"error": "Failed to verify payment", "details": response.text},
                    status=status.HTTP_400_BAD_REQUEST
                )

            chapa_response = response.json()
            
            if chapa_response.get("status") != "success":
                logger.error(f"Chapa verification returned error: {chapa_response}")
                return Response(
                    {"error": "Failed to verify payment", "details": chapa_response},
                    status=status.HTTP_400_BAD_REQUEST
                )

            chapa_status = chapa_response["data"]["status"]
            
            # Update payment status
            if chapa_status == "success":
                payment.status = "SUCCESS"
                payment.payment_date = timezone.now()
                # Update booking status
                payment.booking.status = "confirmed"
                payment.booking.save()
                
                # Send confirmation email using Celery
                send_payment_confirmation_email.delay(str(payment.id))
                
                logger.info(f"Payment {payment.transaction_id} verified successfully")
            else:
                payment.status = "FAILED"
                payment.failure_reason = f"Chapa status: {chapa_status}"
                logger.warning(f"Payment {payment.transaction_id} failed: {chapa_status}")
            
            payment.save()

            return Response({
                "message": "Payment verification successful",
                "transaction_id": payment.transaction_id,
                "status": payment.status,
                "chapa_status": chapa_status,
                "amount": str(payment.amount),
                "currency": payment.currency
            }, status=status.HTTP_200_OK)

        except requests.exceptions.Timeout:
            logger.error("Chapa verification timeout")
            return Response(
                {"error": "Payment verification timeout"}, 
                status=status.HTTP_504_GATEWAY_TIMEOUT
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Chapa verification request error: {str(e)}")
            return Response(
                {"error": "Payment verification service unavailable"}, 
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except Exception as e:
            logger.error(f"Unexpected error in payment verification: {str(e)}")
            return Response(
                {"error": "Internal server error"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def send_payment_confirmation_email(self, payment):
        """Send payment confirmation email"""
        try:
            subject = f"Payment Confirmed - {payment.booking.listing.title}"
            message = f"""
            Dear {payment.booking.guest.get_full_name() or payment.booking.guest.username},
            
            Your payment of {payment.amount} {payment.currency} has been confirmed successfully!
            
            Booking Details:
            - Property: {payment.booking.listing.title}
            - Check-in: {payment.booking.check_in_date}
            - Check-out: {payment.booking.check_out_date}
            - Transaction ID: {payment.transaction_id}
            
            Thank you for choosing our service!
            """
            
            send_mail(
                subject,
                message,
                'noreply@alxtravelapp.local',
                [payment.booking.guest.email],
                fail_silently=True,
            )
            
            logger.info(f"Payment confirmation email sent to {payment.booking.guest.email}")
            
        except Exception as e:
            logger.error(f"Failed to send payment confirmation email: {str(e)}")

@api_view(["POST"])
def chapa_webhook(request):
    """
    Handle Chapa webhook notifications
    """
    try:
        data = request.data
        tx_ref = data.get("tx_ref")
        status_val = data.get("status")
        
        if not tx_ref or not status_val:
            logger.warning("Webhook missing required fields")
            return Response(
                {"error": "Missing required fields"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        payment = Payment.objects.filter(transaction_id=tx_ref).first()
        if not payment:
            logger.warning(f"Webhook: Payment not found for tx_ref: {tx_ref}")
            return Response(
                {"error": "Payment not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Update payment status
        if status_val == "success":
            payment.status = "SUCCESS"
            payment.payment_date = timezone.now()
            # Update booking status
            payment.booking.status = "confirmed"
            payment.booking.save()
            
            # Send confirmation email using Celery
            send_payment_confirmation_email.delay(str(payment.id))
            logger.info(f"Webhook: Payment {tx_ref} confirmed successfully")
        else:
            payment.status = "FAILED"
            payment.failure_reason = f"Webhook status: {status_val}"
            logger.warning(f"Webhook: Payment {tx_ref} failed: {status_val}")

        payment.save()

        return Response({"message": "Webhook processed successfully"})

    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        return Response(
            {"error": "Webhook processing failed"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
