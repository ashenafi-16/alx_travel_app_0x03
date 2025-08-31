import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from .models import Payment

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def send_payment_confirmation_email(self, payment_id):
    """
    Send payment confirmation email as a background task
    """
    try:
        payment = Payment.objects.get(id=payment_id)
        
        if not payment.is_successful:
            logger.warning(f"Payment {payment_id} is not successful, skipping email")
            return False
        
        subject = f"Payment Confirmed - {payment.booking.listing.title}"
        
        # Create email context
        context = {
            'payment': payment,
            'booking': payment.booking,
            'listing': payment.booking.listing,
            'guest': payment.booking.guest,
        }
        
        # Render email templates (you can create HTML templates later)
        message = f"""
        Dear {payment.booking.guest.get_full_name() or payment.booking.guest.username},
        
        Your payment of {payment.amount} {payment.currency} has been confirmed successfully!
        
        Booking Details:
        - Property: {payment.booking.listing.title}
        - Check-in: {payment.booking.check_in_date}
        - Check-out: {payment.booking.check_out_date}
        - Transaction ID: {payment.transaction_id}
        - Payment Date: {payment.payment_date}
        
        Thank you for choosing our service!
        
        Best regards,
        ALX Travel App Team
        """
        
        # Send email
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL or 'noreply@alxtravelapp.local',
            [payment.booking.guest.email],
            fail_silently=False,
        )
        
        logger.info(f"Payment confirmation email sent successfully to {payment.booking.guest.email}")
        return True
        
    except Payment.DoesNotExist:
        logger.error(f"Payment {payment_id} not found")
        return False
    except Exception as exc:
        logger.error(f"Failed to send payment confirmation email: {str(exc)}")
        # Retry the task
        raise self.retry(exc=exc, countdown=60 * 5)  # Retry in 5 minutes

@shared_task(bind=True, max_retries=3)
def send_booking_confirmation_email(self, booking_id):
    """
    Send booking confirmation email as a background task.
    Retries up to 3 times if sending fails.
    """
    try:
        from .models import Booking   # import inside task to avoid circular imports

        booking = Booking.objects.get(id=booking_id)

        subject = f"Booking Confirmed - {booking.listing.title}"

        message = f"""
        Dear {booking.guest.get_full_name() or booking.guest.username},

        Your booking has been confirmed successfully!

        Booking Details:
        - Property: {booking.listing.title}
        - Check-in: {booking.check_in_date}
        - Check-out: {booking.check_out_date}
        - Total Price: {booking.total_price} ETB
        - Guest Count: {booking.guest_count}

        Thank you for choosing our service!

        Best regards,
        ALX Travel App Team
        """

        # Send email
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL or 'noreply@alxtravelapp.local',
            [booking.guest.email],
            fail_silently=False,
        )

        logger.info(f"Booking confirmation email sent successfully to {booking.guest.email}")
        return True

    except Exception as exc:
        logger.error(f"Failed to send booking confirmation email: {str(exc)}")
        # Retry in 5 minutes if error occurs
        raise self.retry(exc=exc, countdown=60 * 5)

@shared_task
def cleanup_failed_payments():
    """
    Clean up failed payments older than 24 hours
    """
    from django.utils import timezone
    from datetime import timedelta
    
    cutoff_time = timezone.now() - timedelta(hours=24)
    failed_payments = Payment.objects.filter(
        status='FAILED',
        created_at__lt=cutoff_time
    )
    
    count = failed_payments.count()
    failed_payments.delete()
    
    logger.info(f"Cleaned up {count} failed payments older than 24 hours")
    return count
