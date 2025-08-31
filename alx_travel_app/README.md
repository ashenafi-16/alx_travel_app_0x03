# ALX Travel App

A comprehensive travel accommodation booking platform built with Django REST Framework, featuring **Chapa Payment Gateway integration** for secure payment processing.

## 🚀 Features

- **Property Listings**: Browse and search for accommodations
- **Booking System**: Reserve properties with date selection
- **Payment Integration**: Secure payment processing via Chapa Gateway
- **User Management**: Host and guest accounts
- **Admin Interface**: Full Django admin for property, booking, and payment management
- **API Documentation**: Swagger/OpenAPI documentation
- **Filtering & Search**: Advanced property search with multiple criteria
- **Email Notifications**: Automated confirmation emails via Celery
- **Webhook Support**: Real-time payment status updates

## 💳 Payment Integration

### Chapa Payment Gateway
This application integrates with [Chapa](https://developer.chapa.co/) for secure payment processing:

- **Payment Initiation**: Create secure payment links for bookings
- **Payment Verification**: Verify payment status with Chapa API
- **Webhook Handling**: Real-time payment status updates
- **Multiple Payment Methods**: Support for various payment options
- **Transaction Tracking**: Complete payment history and status management

### Payment Workflow
1. User creates a booking
2. Payment is initiated via Chapa API
3. User is redirected to secure payment page
4. Payment completion triggers webhook
5. Confirmation email is sent via Celery
6. Booking status is updated automatically

## 🏗️ Project Structure

```
alx_travel_app/
├── alx_travel_app/          # Main project directory
│   ├── alx_travel_app/      # Project settings and configuration
│   │   ├── settings.py      # Django settings with payment config
│   │   ├── urls.py          # Main URL configuration
│   │   ├── celery.py        # Celery configuration
│   │   └── wsgi.py          # WSGI configuration
│   ├── listings/            # Main app for properties, bookings, and payments
│   │   ├── models.py        # Listing, Booking, and Payment models
│   │   ├── views.py         # API views with payment endpoints
│   │   ├── serializers.py   # DRF serializers including payment
│   │   ├── urls.py          # App URL routing
│   │   ├── admin.py         # Admin interface configuration
│   │   └── tasks.py         # Celery background tasks
│   ├── manage.py            # Django management script
│   └── requirements.txt     # Python dependencies
```

## 📊 Models

### Listing
- Property details (title, description, address)
- Location information (city, state, country, zip code)
- Property specifications (bedrooms, bathrooms, max guests)
- Pricing (per night, cleaning fee, service fee)
- Amenities and house rules
- Host information and verification status

### Booking
- Guest and listing references
- Check-in and check-out dates
- Total price calculation
- Booking status management
- Guest count and special requests

### Payment
- **Transaction tracking**: Unique transaction IDs and references
- **Payment status**: Pending, Success, Failed, Cancelled
- **Payment methods**: Chapa, Bank Transfer, Mobile Money
- **Amount and currency**: Support for multiple currencies
- **Timestamps**: Creation, update, and payment completion times
- **Failure handling**: Detailed failure reasons and logging

## 🔌 API Endpoints

### Listings
- `GET /api/listings/` - List all properties
- `POST /api/listings/` - Create new property (authenticated)
- `GET /api/listings/{id}/` - Get specific property
- `PUT /api/listings/{id}/` - Update property (owner only)
- `DELETE /api/listings/{id}/` - Delete property (owner only)

### Bookings
- `GET /api/bookings/` - List user's bookings (authenticated)
- `POST /api/bookings/` - Create new booking (authenticated)
- `GET /api/bookings/{id}/` - Get specific booking
- `PUT /api/bookings/{id}/` - Update booking (owner only)
- `DELETE /api/bookings/{id}/` - Cancel booking (owner only)

### Payments
- `GET /api/payments/` - List user's payments (authenticated)
- `POST /api/payment/init/` - Initialize payment for booking
- `GET /api/payment/verify/{transaction_id}/` - Verify payment status
- `POST /api/payment/webhook/` - Chapa webhook endpoint

### Query Parameters for Listings
- `city` - Filter by city name
- `property_type` - Filter by property type
- `min_price` / `max_price` - Price range filtering
- `available` - Show only available properties

## 🛠️ Installation

### Prerequisites
- Python 3.8+
- PostgreSQL (recommended) or SQLite
- Redis (for Celery)
- Chapa API account

### 1. Clone the repository
```bash
git clone <repository-url>
cd alx_travel_app
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Configuration
Create a `.env` file in the project root:
```env
# Django
DEBUG=True
SECRET_KEY=your-secret-key

# Database
ENV=dev
DB_NAME=alx_travel_db
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# Chapa Payment Gateway
CHAPA_SECRET_KEY=your-chapa-secret-key

# Email Configuration
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@alxtravelapp.local

# Redis (for Celery)
REDIS_URL=redis://localhost:6379/0
```

### 5. Run migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create superuser
```bash
python manage.py createsuperuser
```

### 7. Start services
```bash
# Terminal 1: Django server
python manage.py runserver

# Terminal 2: Redis (if not running)
redis-server

# Terminal 3: Celery worker
celery -A alx_travel_app worker -l info

# Terminal 4: Celery beat (for scheduled tasks)
celery -A alx_travel_app beat -l info
```

## 🔑 Chapa API Setup

### 1. Create Chapa Account
- Visit [Chapa Developer Portal](https://developer.chapa.co/)
- Sign up for a developer account
- Complete verification process

### 2. Get API Keys
- Navigate to API Keys section
- Generate a new secret key
- Add to your `.env` file as `CHAPA_SECRET_KEY`

### 3. Configure Webhooks
- Set webhook URL: `https://yourdomain.com/api/payment/webhook/`
- Enable webhook notifications
- Test webhook delivery

### 4. Test Environment
- Use Chapa sandbox for testing
- Test payment flows with test cards
- Verify webhook handling

## 📧 Email Configuration

### SMTP Setup
The application supports various SMTP providers:

#### Gmail
```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

#### Other Providers
- Update `EMAIL_HOST`, `EMAIL_PORT`, and `EMAIL_USE_TLS` accordingly
- Ensure proper authentication credentials

### Email Templates
- Payment confirmation emails
- Booking confirmation emails
- Customizable email content
- HTML email support (future enhancement)

## 🚀 Usage

### Admin Interface
- Access at `/admin/`
- Manage properties, bookings, and payments
- Monitor payment transactions
- View system activity logs

### API Documentation
- Swagger UI: `/swagger/`
- ReDoc: `/redoc/`
- Interactive API testing
- Request/response examples

### Payment Testing
1. Create a test listing
2. Make a test booking
3. Initiate payment via `/api/payment/init/`
4. Complete payment on Chapa checkout page
5. Verify payment status via `/api/payment/verify/{id}/`
6. Check webhook handling

## 🔒 Security Features

- **API Key Management**: Secure storage in environment variables
- **User Authentication**: Django's built-in authentication system
- **Permission Control**: Role-based access control
- **Input Validation**: Comprehensive data validation
- **Error Handling**: Secure error responses
- **Logging**: Detailed audit trails

## 📝 Testing

### Run Tests
```bash
python manage.py test
```

### Payment Flow Testing
1. **Unit Tests**: Test individual components
2. **Integration Tests**: Test payment workflows
3. **API Tests**: Test all endpoints
4. **Webhook Tests**: Test payment notifications

### Test Data
- Use Chapa sandbox environment
- Test with various payment scenarios
- Verify error handling
- Test webhook reliability

## 🐛 Troubleshooting

### Common Issues

#### Payment Initiation Fails
- Check `CHAPA_SECRET_KEY` configuration
- Verify network connectivity
- Check Chapa API status
- Review error logs

#### Webhook Not Received
- Verify webhook URL configuration
- Check server accessibility
- Review webhook logs
- Test webhook delivery

#### Email Not Sent
- Verify email configuration
- Check Celery worker status
- Review email logs
- Test SMTP connectivity

### Debug Mode
Enable debug logging in settings:
```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'listings': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```

## 🔄 Deployment

### Production Checklist
- [ ] Set `DEBUG=False`
- [ ] Configure production database
- [ ] Set secure `SECRET_KEY`
- [ ] Configure production email settings
- [ ] Set up SSL/HTTPS
- [ ] Configure production Redis
- [ ] Set up monitoring and logging
- [ ] Configure backup strategies

### Docker Support
```bash
# Build and run with Docker
docker-compose up --build
```

### Environment Variables
Ensure all required environment variables are set in production:
- Database credentials
- Chapa API keys
- Email configuration
- Redis connection
- Security settings

## 📚 Additional Resources

- [Chapa API Documentation](https://developer.chapa.co/docs)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Celery Documentation](https://docs.celeryproject.org/)
- [Django Deployment Guide](https://docs.djangoproject.com/en/stable/howto/deployment/)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### Development Guidelines
- Follow PEP 8 style guidelines
- Add comprehensive docstrings
- Include unit tests for new features
- Update documentation as needed

## 📄 License

This project is licensed under the BSD License.

## 🆘 Support

For questions or support:
- **Email**: contact@alxtravelapp.local
- **Documentation**: Check the `/swagger/` endpoint
- **Issues**: Use GitHub issue tracker

## 🎯 Learning Outcomes

Upon completing this project, you will be able to:

✅ **Successfully connect Django to Chapa API**
- Configure API credentials securely
- Handle authentication and authorization
- Manage API rate limits and errors

✅ **Implement complete payment workflows**
- Initiate payments with proper validation
- Handle payment status updates
- Manage transaction lifecycle

✅ **Build robust payment systems**
- Implement webhook handling
- Manage payment failures gracefully
- Track payment history comprehensively

✅ **Integrate background processing**
- Use Celery for email notifications
- Handle asynchronous tasks
- Manage task scheduling and retries

✅ **Test payment integrations**
- Use sandbox environments
- Verify complete payment flows
- Handle edge cases and errors

This project demonstrates industry-standard payment gateway integration, covering secure payment initiation, transaction tracking, verification, and automated communication - essential skills for professional backend development in fintech, travel, and e-commerce solutions.
