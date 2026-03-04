
'''Key Features Now in Place

Product Model

Barcode enabled

Profit calculation

Batch Model

Tracks received quantity and remaining quantity

Expiry date is non-editable

Automatically locks expired stock

Sends email alert if batch is expiring soon

Logs which user received the batch

ExpiredRecord Model

Automatic deduction from batch quantity

Calculates financial loss

Sale Model

FIFO automatic selling (oldest batch sold first)

Prevents selling expired or locked batches

Compatible with barcode scanning '''



from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from datetime import date, timedelta
from django.core.mail import send_mail
from decimal import Decimal
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


# -------------------------------
# Category Model
# -------------------------------
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

# -------------------------------
# Product Model
# -------------------------------
class Product(models.Model):
    name = models.CharField(max_length=100)
    barcode = models.CharField(max_length=100, unique=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)

    quantity = models.PositiveIntegerField(default=0)  # Current stock
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    # Editable per-product low stock threshold
    low_stock_threshold = models.PositiveIntegerField(
        default=5,
        help_text="Quantity at or below which product is considered low stock"
    )



    def profit_amount(self):
        return self.selling_price - self.cost_price

    def profit_percentage(self):
        if self.cost_price and self.cost_price > Decimal('0'):
            return (self.profit_amount() / self.cost_price) * Decimal('100')
        return Decimal('0')

    def __str__(self):
        return self.name

# -------------------------------
# StockEntry Model
# -------------------------------
class StockEntry(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity_received = models.PositiveIntegerField()
    date_received = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.quantity_received} of {self.product.name} on {self.date_received}"

# -------------------------------
# Signals to Auto-update Product Quantity
# -------------------------------
@receiver(post_save, sender=StockEntry)
def update_product_quantity_on_add(sender, instance, created, **kwargs):
    if created:
        instance.product.quantity += instance.quantity_received
        instance.product.save()

@receiver(post_delete, sender=StockEntry)
def update_product_quantity_on_delete(sender, instance, **kwargs):
    instance.product.quantity -= instance.quantity_received
    if instance.product.quantity < 0:
        instance.product.quantity = 0
    instance.product.save()

# -------------------------------
# Batch Model
# -------------------------------
class Batch(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    batch_number = models.CharField(max_length=100, unique=True)

    quantity_received = models.IntegerField()
    quantity_remaining = models.IntegerField()

    expiry_date = models.DateField()
    received_date = models.DateField(auto_now_add=True)

    received_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    is_locked = models.BooleanField(default=False)

    def clean(self):
        if self.pk:
            old = Batch.objects.get(pk=self.pk)
            if old.expiry_date != self.expiry_date:
                raise ValidationError("Expiry date cannot be changed after creation.")

    def is_expired(self):
        return date.today() > self.expiry_date

    def is_expiring_soon(self):
        return date.today() + timedelta(days=7) >= self.expiry_date

    def save(self, *args, **kwargs):
        if self.is_expired():
            self.is_locked = True
            self.quantity_remaining = 0
        super().save(*args, **kwargs)
        if self.is_expiring_soon() and not self.is_locked:
            send_mail(
                "Product Expiry Warning",
                f"{self.product.name} (Batch {self.batch_number}) is expiring on {self.expiry_date}",
                "yourstore@email.com",
                ["manager@email.com"],
                fail_silently=True,
            )

    def __str__(self):
        return f"{self.product.name} - {self.batch_number}"

# -------------------------------
# ExpiredRecord Model
# -------------------------------
class ExpiredRecord(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    quantity_expired = models.IntegerField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    def total_loss(self):
        return self.quantity_expired * self.batch.product.cost_price

    def save(self, *args, **kwargs):
        if self.quantity_expired > self.batch.quantity_remaining:
            raise ValueError("Cannot expire more than available quantity.")
        self.batch.quantity_remaining -= self.quantity_expired
        self.batch.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.batch.product.name} expired ({self.quantity_expired})"

# -------------------------------
# Sale Model
# -------------------------------
class Sale(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity_sold = models.IntegerField()
    sold_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    sold_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        remaining_qty = self.quantity_sold
        batches = Batch.objects.filter(
            product=self.product,
            is_locked=False,
            quantity_remaining__gt=0
        ).order_by('received_date')

        for batch in batches:
            if remaining_qty <= 0:
                break
            if batch.quantity_remaining >= remaining_qty:
                batch.quantity_remaining -= remaining_qty
                batch.save()
                remaining_qty = 0
            else:
                remaining_qty -= batch.quantity_remaining
                batch.quantity_remaining = 0
                batch.save()

        if remaining_qty > 0:
            raise ValueError("Not enough stock available to complete sale.")

        self.product.quantity -= self.quantity_sold
        if self.product.quantity < 0:
            self.product.quantity = 0

        # Low-stock email alert per-product threshold
        if self.product.quantity <= self.product.low_stock_threshold:
            send_mail(
                "Low Stock Alert",
                f"{self.product.name} is low on stock ({self.product.quantity} left).",
                "yourstore@email.com",
                ["manager@email.com"],
                fail_silently=True,
            )

        self.product.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Sale: {self.product.name} x {self.quantity_sold} by {self.sold_by.username if self.sold_by else 'Unknown'}"


