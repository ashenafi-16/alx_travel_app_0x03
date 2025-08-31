from django.contrib import admin
from .models import Listing, Booking, Payment

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'host', 'city', 'country', 'property_type', 'price_per_night', 'is_available', 'is_verified', 'created_at')
    list_filter = ('property_type', 'is_available', 'is_verified', 'city', 'country', 'created_at')
    search_fields = ('title', 'description', 'address', 'city', 'country')
    list_editable = ('is_available', 'is_verified')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'host')
        }),
        ('Location', {
            'fields': ('address', 'city', 'state', 'country', 'zip_code')
        }),
        ('Property Details', {
            'fields': ('property_type', 'bedrooms', 'bathrooms', 'max_guests')
        }),
        ('Pricing', {
            'fields': ('price_per_night', 'cleaning_fee', 'service_fee')
        }),
        ('Additional Information', {
            'fields': ('amenities', 'house_rules')
        }),
        ('Status', {
            'fields': ('is_available', 'is_verified')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'listing', 'guest', 'check_in_date', 'check_out_date', 'total_price', 'status', 'guest_count', 'created_at')
    list_filter = ('status', 'check_in_date', 'check_out_date', 'created_at')
    search_fields = ('listing__title', 'guest__username', 'guest__email')
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at', 'duration')
    
    fieldsets = (
        ('Booking Information', {
            'fields': ('listing', 'guest', 'status')
        }),
        ('Dates & Guests', {
            'fields': ('check_in_date', 'check_out_date', 'guest_count')
        }),
        ('Pricing', {
            'fields': ('total_price',)
        }),
        ('Additional Information', {
            'fields': ('special_requests',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'duration'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'amount', 'currency', 'status', 'payment_method', 'transaction_id', 'created_at')
    list_filter = ('status', 'payment_method', 'currency', 'created_at')
    search_fields = ('transaction_id', 'chapa_tx_ref', 'booking__listing__title', 'booking__guest__username')
    list_editable = ('status',)
    readonly_fields = ('internal_ref', 'created_at', 'updated_at', 'payment_date')
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('booking', 'amount', 'currency', 'status', 'payment_method')
        }),
        ('Transaction Details', {
            'fields': ('transaction_id', 'chapa_tx_ref', 'checkout_url')
        }),
        ('Additional Information', {
            'fields': ('internal_ref', 'payment_date', 'failure_reason')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('booking__listing', 'booking__guest')
