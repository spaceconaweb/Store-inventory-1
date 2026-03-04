from datetime import date, timedelta

class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'barcode', 'category', 'quantity_colored',
        'cost_price', 'selling_price', 'profit_percentage_display',
        'created_at', 'expiry_alert', 'sell_product_button'
    )
    list_filter = ('category',)
    search_fields = ('name', 'barcode')

    # Profit %
    def profit_percentage_display(self, obj):
        return f"{obj.profit_percentage():.2f} %"
    profit_percentage_display.short_description = 'Profit %'

    # Highlight low stock
    def quantity_colored(self, obj):
        if obj.quantity <= LOW_STOCK_THRESHOLD:
            return format_html('<span style="color: red; font-weight: bold;">{}</span>', obj.quantity)
        return obj.quantity
    quantity_colored.admin_order_field = 'quantity'
    quantity_colored.short_description = 'Quantity'

    # Expiry alert column
    def expiry_alert(self, obj):
        today = date.today()
        alert_days = 7  # define how close to expiry triggers warning
        near_expiry_records = ExpiredRecord.objects.filter(
            product=obj,
            expired_date__gte=today,
            expired_date__lte=today + timedelta(days=alert_days)
        )
        expired_records = ExpiredRecord.objects.filter(
            product=obj,
            expired_date__lt=today
        )

        if expired_records.exists():
            return format_html('<span style="color: red; font-weight: bold;">EXPIRED!</span>')
        elif near_expiry_records.exists():
            return format_html('<span style="color: orange; font-weight: bold;">Near Expiry</span>')
        return ''
    expiry_alert.short_description = 'Expiry Status'

    # Sell Product button
    def sell_product_button(self, obj):
        return format_html(
            '<a class="button" href="{}">Sell</a>',
            f'/admin/inventory/product/{obj.id}/sell/'
        )
    sell_product_button.short_description = 'Sell Product'

    # ... include all your get_urls and process_sell methods as before