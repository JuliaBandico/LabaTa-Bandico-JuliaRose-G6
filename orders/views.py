from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ItemFormSet, OrderForm, ServiceForm
from .models import Order, OrderItem, Service
from django.utils import timezone


def _get_shop(request):
    profile = getattr(request.user, "profile", None)
    return getattr(profile, "shop", None)


@login_required
def staff_dashboard(request):
    shop = _get_shop(request)
    shop_orders = Order.objects.filter(shop=shop).select_related("customer", "created_by")

    today_start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    active_statuses = [
        Order.Status.RECEIVED,
        Order.Status.WASHING,
        Order.Status.DRYING,
        Order.Status.FOLDING,
        Order.Status.READY,
    ]
    in_progress_statuses = [
        Order.Status.RECEIVED,
        Order.Status.WASHING,
        Order.Status.DRYING,
        Order.Status.FOLDING,
    ]

    order_stats = {
        "active": shop_orders.filter(status__in=active_statuses).count(),
        "ready": shop_orders.filter(status=Order.Status.READY).count(),
        "today_count": shop_orders.filter(created_at__gte=today_start).count(),
    }
    in_progress = shop_orders.filter(status__in=in_progress_statuses).order_by("created_at")

    return render(
        request,
        "accounts/counter_staff_dashboard.html",
        {
            "shop": shop,
            "order_stats": order_stats,
            "in_progress": in_progress,
            "title": "Staff Dashboard",
        },
    )


@login_required
def order_list(request):
    shop = _get_shop(request)
    orders = Order.objects.filter(shop=shop).select_related("customer", "created_by")
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_create(request):
    shop = _get_shop(request)
    order = Order(shop=shop, created_by=request.user)

    if request.method == "POST":
        formset = ItemFormSet(request.POST, instance=order, form_kwargs={"shop": shop})
        form = OrderForm(request.POST, instance=order, shop=shop, formset=formset)

        formset_valid = formset.is_valid()
        form_valid = form.is_valid()

        if form_valid and formset_valid:
            saved_order = form.save(commit=False)
            saved_order.shop = shop
            if not saved_order.created_by_id:
                saved_order.created_by = request.user
            saved_order.save()

            formset.instance = saved_order
            formset.save()

            if "addons" in form.cleaned_data:
                existing_service_ids = set(saved_order.items.values_list("service_id", flat=True))
                for addon in form.cleaned_data.get("addons") or []:
                    if addon.pk not in existing_service_ids:
                        OrderItem.objects.create(
                            order=saved_order,
                            service=addon,
                            quantity=1,
                            unit_price=addon.price,
                        )

            saved_order.recalc_total()
            saved_order.save(update_fields=["total"])
            messages.success(request, f"Order #{saved_order.pk} created.")
            return redirect("orders:list")
    else:
        formset = ItemFormSet(instance=order, form_kwargs={"shop": shop})
        form = OrderForm(instance=order, shop=shop, formset=formset)

    return render(
        request,
        "orders/order_form.html",
        {
            "title": "New order",
            "form": form,
            "formset": formset,
        },
    )


@login_required
def order_detail(request, pk):
    shop = _get_shop(request)
    order = get_object_or_404(Order, pk=pk, shop=shop)
    role = getattr(getattr(request.user, "profile", None), "role", "")
    can_manage = role in {"counter_staff", "staff", "owner", "shop_owner", "admin"} or request.user.is_staff
    can_delete = role in {"owner", "shop_owner", "admin"} or request.user.is_superuser
    return render(
        request,
        "orders/order_detail.html",
        {
            "order": order,
            "can_manage": can_manage,
            "can_delete": can_delete,
        },
    )


@login_required
def order_update(request, pk):
    shop = _get_shop(request)
    order = get_object_or_404(Order, pk=pk, shop=shop)
    if not order.is_editable:
        messages.error(request, "Only orders in Received can be edited.")
        return redirect("orders:detail", pk=order.pk)

    if request.method == "POST":
        formset = ItemFormSet(request.POST, instance=order, form_kwargs={"shop": shop})
        form = OrderForm(request.POST, instance=order, shop=shop, formset=formset)
        formset_valid = formset.is_valid()
        form_valid = form.is_valid()
        if form_valid and formset_valid:
            saved_order = form.save()
            formset.save()
            saved_order.recalc_total()
            saved_order.save(update_fields=["total"])
            messages.success(request, f"Order #{saved_order.pk} updated.")
            return redirect("orders:detail", pk=saved_order.pk)
    else:
        formset = ItemFormSet(instance=order, form_kwargs={"shop": shop})
        form = OrderForm(instance=order, shop=shop, formset=formset)

    return render(
        request,
        "orders/order_form.html",
        {
            "title": f"Edit Order #{order.pk}",
            "form": form,
            "formset": formset,
            "order": order,
        },
    )


order_edit = order_update


@login_required
def order_advance(request, pk):
    shop = _get_shop(request)
    order = get_object_or_404(Order, pk=pk, shop=shop)
    if request.method == "POST" and order.next_status:
        order.status = order.next_status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Order #{order.pk} moved to {order.get_status_display()}.")
    return redirect("orders:detail", pk=order.pk)


@login_required
def order_cancel(request, pk):
    shop = _get_shop(request)
    order = get_object_or_404(Order, pk=pk, shop=shop)
    if not order.is_editable:
        messages.error(request, "Only orders in Received can be cancelled.")
        return redirect("orders:detail", pk=order.pk)
    if request.method == "POST":
        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Order #{order.pk} cancelled.")
    return redirect("orders:detail", pk=order.pk)


@login_required
def order_delete(request, pk):
    shop = _get_shop(request)
    order = get_object_or_404(Order, pk=pk, shop=shop)
    if request.method == "POST":
        order.delete()
        messages.success(request, "Order deleted.")
        return redirect("orders:list")
    return render(request, "orders/order_confirm_delete.html", {"order": order})


@login_required
def service_list(request):
    shop = _get_shop(request)
    services = Service.objects.filter(shop=shop).order_by("name")
    return render(request, "orders/service_list.html", {"services": services})


@login_required
def service_create(request):
    shop = _get_shop(request)
    if request.method == "POST":
        form = ServiceForm(request.POST, shop=shop)
        if form.is_valid():
            service = form.save(commit=False)
            service.shop = shop
            service.save()
            messages.success(request, f"Service “{service.name}” added.")
            return redirect("orders:services")
    else:
        form = ServiceForm(shop=shop)
    return render(request, "orders/service_form.html", {"title": "Add a service", "form": form})


@login_required
def service_update(request, pk):
    shop = _get_shop(request)
    service = get_object_or_404(Service, pk=pk, shop=shop)
    if request.method == "POST":
        form = ServiceForm(request.POST, instance=service, shop=shop)
        if form.is_valid():
            form.save()
            messages.success(request, f"Service “{service.name}” updated.")
            return redirect("orders:services")
    else:
        form = ServiceForm(instance=service, shop=shop)
    return render(request, "orders/service_form.html", {"title": "Edit service", "form": form, "service": service})


@login_required
def service_toggle(request, pk):
    shop = _get_shop(request)
    service = get_object_or_404(Service, pk=pk, shop=shop)
    if request.method == "POST":
        service.is_active = not service.is_active
        service.save(update_fields=["is_active"])
        messages.success(request, f"Service “{service.name}” status updated.")
    return redirect("orders:services")