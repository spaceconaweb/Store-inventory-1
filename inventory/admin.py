# Register your models here.
from django.contrib import admin, messages
from django.utils.html import format_html
from django.shortcuts import redirect
from django.urls import path
from django import forms
from django.template.response import TemplateResponse
from datetime import date, timedelta
from .models import Category, Product, StockEntry, Sale, Batch, ExpiredRecord

# -------------------------------
# Sell Product Form
# -------------------------------
class SellProductForm(forms.Form):
    _selected_action = forms.CharField(widget=forms.MultipleHiddenInput)
    quantity_sold = forms.IntegerField(min_value=1, label="Quantity to Sell")

# -------------------------------
# Product Admin
# -------------------------------
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'barcode', 'category', 'quantity_colored',
        'cost_price', 'selling_price', 'profit_percentage_display',
        'created_at', 'expiry_alert', 'sell_product_button'
    )
    list_filter = ('category',)
    search_fields = ('name', 'barcode')

    DEFAULT_LOW_STOCK_THRESHOLD = 5  # fallback threshold

    # Profit percentage nicely formatted
    def profit_percentage_display(self, obj):
        try:
            return f"{obj.profit_percentage():.2f} %"
        except Exception:
            return "-"
    profit_percentage_display.short_description = 'Profit %'

    # Highlight low stock safely
    def quantity_colored(self, obj):
        qty = obj.quantity if obj.quantity is not None else 0
        threshold = getattr(obj, 'low_stock_threshold', self.DEFAULT_LOW_STOCK_THRESHOLD)
        if qty <= threshold:
            return format_html('<span style="color:red; font-weight:bold;">{}</span>', qty)
        return format_html('<span>{}</span>', qty)
    quantity_colored.short_description = 'Quantity'

    # Highlight expiry alert
    def expiry_alert(self, obj):
        expired = obj.batch_set.filter(quantity_remaining__gt=0, is_locked=True).exists()
        expiring_soon = obj.batch_set.filter(quantity_remaining__gt=0, is_locked=False, expiry_date__lte=date.today() + timedelta(days=7)).exists()
        if expired:
            return format_html('<span style="color:red; font-weight:bold;">Expired</span>')
        if expiring_soon:
            return format_html('<span style="color:orange; font-weight:bold;">Near Expiry</span>')
        return format_html('<span style="color:green;">OK</span>')
    expiry_alert.short_description = 'Expiry Status'

    # Sell Product button
    def sell_product_button(self, obj):
        if obj and obj.pk:
            return format_html(
                '<a class="button" href="/admin/inventory/product/{}/sell/">Sell</a>',
                obj.pk
            )
        return "-"
    sell_product_button.short_description = 'Sell Product'

    # -------------------------------
    # Add custom URL for selling
    # -------------------------------
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:product_id>/sell/', self.admin_site.admin_view(self.process_sell), name='product-sell'),
        ]
        return custom_urls + urls

    def process_sell(self, request, product_id, *args, **kwargs):
        product = self.get_object(request, product_id)

        if request.method == 'POST':
            form = SellProductForm(request.POST)
            if form.is_valid():
                quantity = form.cleaned_data['quantity_sold']
                if quantity > product.quantity:
                    self.message_user(request, f"Not enough stock to sell {quantity} units.", level=messages.ERROR)
                    return redirect(f'/admin/inventory/product/{product_id}/change/')
                Sale.objects.create(
                    product=product,
                    quantity_sold=quantity,
                    sold_by=request.user
                )
                self.message_user(request, f"Successfully sold {quantity} units of {product.name}.")
                return redirect(f'/admin/inventory/product/{product_id}/change/')
        else:
            form = SellProductForm(initial={'_selected_action': product_id})

        return TemplateResponse(
            request,
            "admin/sell_product.html",
            context={'form': form, 'product': product}
        )

# -------------------------------
# StockEntry Admin
# -------------------------------
class StockEntryAdmin(admin.ModelAdmin):
    list_display = ('product', 'quantity_received', 'date_received')
    list_filter = ('product', 'date_received')
    search_fields = ('product__name',)

# -------------------------------
# Sale Admin
# -------------------------------
class SaleAdmin(admin.ModelAdmin):
    list_display = ('product', 'quantity_sold', 'sold_by', 'sold_at')
    list_filter = ('product', 'sold_by', 'sold_at')
    search_fields = ('product__name', 'sold_by__username')

# -------------------------------
# Batch Admin
# -------------------------------
class BatchAdmin(admin.ModelAdmin):
    list_display = ('product', 'batch_number', 'quantity_remaining', 'expiry_date', 'is_locked')
    list_filter = ('product', 'is_locked', 'expiry_date')
    search_fields = ('product__name',)

# -------------------------------
# ExpiredRecord Admin
# -------------------------------
class ExpiredRecordAdmin(admin.ModelAdmin):
    list_display = ('batch', 'quantity_expired', 'recorded_at', 'total_loss')
    search_fields = ('batch__product__name',)

# -------------------------------
# Register All
# -------------------------------
admin.site.register(Category)
admin.site.register(Product, ProductAdmin)
admin.site.register(StockEntry, StockEntryAdmin)
admin.site.register(Sale, SaleAdmin)
admin.site.register(Batch, BatchAdmin)
admin.site.register(ExpiredRecord, ExpiredRecordAdmin)


# Change header to your store
admin.site.site_header = "Bluemagic Grocery Store Admin"
admin.site.site_title = "Bluem Grocery Store Portal"
admin.site.index_title = "Welcome to Bluem Grocery Dashboard"





