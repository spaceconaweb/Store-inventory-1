
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from datetime import date, timedelta
from .models import Product, Batch, Sale
from .forms import SellProductForm

# -------------------------------
# Sell product by scanning barcode
# -------------------------------

@login_required
def sell_by_barcode(request):
    if request.method == 'POST':
        form = SellProductForm(request.POST)
        if form.is_valid():
            barcode = form.cleaned_data['barcode']
            quantity = form.cleaned_data['quantity']
            try:
                product = get_object_or_404(Product, barcode=barcode)
                Sale.objects.create(
                    product=product,
                    quantity_sold=quantity,
                    sold_by=request.user
                )
                messages.success(request, f"Sold {quantity} x {product.name} successfully!")
                return redirect('sell_by_barcode')
            except ValueError as e:
                messages.error(request, str(e))
            except Product.DoesNotExist:
                messages.error(request, "Product not found with that barcode.")
    else:
        form = SellProductForm()

    return render(request, 'sell_by_barcode.html', {'form': form})


# -------------------------------
# Dashboard showing stock alerts
# -------------------------------
@login_required
def dashboard(request):
    today = date.today()
    warning_days = today + timedelta(days=7)

    # Expired batches
    expired_batches = Batch.objects.filter(
        is_locked=True,
        quantity_remaining=0
    )

    # Expiring soon (next 7 days)
    expiring_soon_batches = Batch.objects.filter(
        is_locked=False,
        expiry_date__lte=warning_days,
        quantity_remaining__gt=0
    )

    context = {
        'expired_batches': expired_batches,
        'expiring_soon_batches': expiring_soon_batches,
    }
    return render(request, 'dashboard.html', context)












