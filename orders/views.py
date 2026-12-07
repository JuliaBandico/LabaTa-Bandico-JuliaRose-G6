from decimal import Decimal

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ItemFormSet, OrderForm, ServiceForm, ServicePriceForm
from .models import Order, Service
from .permissions import (
    CUSTOMER, OWNER, STAFF, is_staff_role, role_flags, role_of, roles_required, shop_of,
)


def _scope(user):
    """Customers: own orders. Staff and owner: only their own shop's orders."""
    qs = Order.objects.select_related("customer", "created_by", "shop").prefetch_related("items__service")
    role = role_of(user)
    if role == CUSTOMER:
        return qs.filter(customer=user)
    if role in (STAFF, OWNER):
        shop = shop_of(user)
        return qs.filter(shop=shop) if shop else qs.none()
    return qs.none()


@roles_required(CUSTOMER, STAFF, OWNER)
def order_list(request):
    orders = _scope(request.user)
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()
    if status and status in Order.Status.values:
        orders = orders.filter(status=status)
    elif status:
        status = ""
    if q and is_staff_role(request.user):
        orders = orders.filter(Q(customer__username__icontains=q) | Q(claim_code__iexact=q))
    ctx = {"orders": orders, "statuses": Order.Status.choices, "status": status, "q": q}
    ctx.update(role_flags(request.user))
    return render(request, "orders/order_list.html", ctx)


@roles_required(CUSTOMER, STAFF, OWNER)
def order_detail(request, pk):
    order = get_object_or_404(_scope(request.user), pk=pk)
    ctx = {"order": order}
    ctx.update(role_flags(request.user))
    return render(request, "orders/order_detail.html", ctx)


def _save_order(request, form, formset, success_msg):
    """Persist order and its line items atomically, then recalculate server-side total."""
    try:
        with transaction.atomic():
            order = form.save(commit=False)
            if order.pk is None:
                order.created_by = request.user
            order.save()
            formset.instance = order
            formset.save()
            # Query the database, not a previously prefetched list of line items.
            order.recalc_total()
            order.save(update_fields=["total", "updated_at"])
    except IntegrityError:
        form.add_error(None, "Order could not be saved. Reload the page and try again.")
        messages.error(request, "Order was not saved.")
        return None
    messages.success(request, success_msg.format(order=order))
    return order


@roles_required(STAFF)
def order_create(request):
    shop = shop_of(request.user)
    order_instance = Order(shop=shop, created_by=request.user)
    if request.method == "POST":
        formset = ItemFormSet(request.POST, instance=order_instance, form_kwargs={"shop": shop})
        form = OrderForm(request.POST, instance=order_instance, shop=shop, formset=formset)
        formset_valid = formset.is_valid()
        form_valid = form.is_valid()
        if form_valid and formset_valid:
            order = _save_order(
                request,
                form,
                formset,
                "Order #{order.pk} created. Change due: ₱{order.change:.2f}.",
            )
            if order is not None:
                return redirect("orders:detail", pk=order.pk)
        messages.error(request, "Could not create order. Please fix the errors below.")
    else:
        formset = ItemFormSet(instance=order_instance, form_kwargs={"shop": shop})
        form = OrderForm(instance=order_instance, shop=shop, formset=formset)

    ctx = {"form": form, "formset": formset, "title": "New order"}
    ctx.update(role_flags(request.user))
    return render(request, "orders/order_form.html", ctx)


@roles_required(STAFF)
@transaction.atomic
def order_update(request, pk):
    shop = shop_of(request.user)
    order = get_object_or_404(_scope(request.user).select_related(None).prefetch_related(None).select_for_update(), pk=pk)
    if not order.is_editable:
        messages.error(request, "Only orders still in “Received” can be edited.")
        return redirect("orders:detail", pk=pk)

    if request.method == "POST":
        formset = ItemFormSet(request.POST, instance=order, form_kwargs={"shop": shop})
        form = OrderForm(request.POST, instance=order, shop=shop, formset=formset)
        formset_valid = formset.is_valid()
        form_valid = form.is_valid()
        if form_valid and formset_valid:
            if _save_order(request, form, formset, "Order #{order.pk} updated."):
                return redirect("orders:detail", pk=pk)
        messages.error(request, "Could not update order. Please fix the errors below.")
    else:
        formset = ItemFormSet(instance=order, form_kwargs={"shop": shop})
        form = OrderForm(instance=order, shop=shop, formset=formset)

    ctx = {"form": form, "formset": formset, "title": f"Edit order #{order.pk}", "order": order}
    ctx.update(role_flags(request.user))
    return render(request, "orders/order_form.html", ctx)


@require_POST
@roles_required(STAFF)
def order_advance(request, pk):
    with transaction.atomic():
        order = get_object_or_404(_scope(request.user).select_related(None).prefetch_related(None).select_for_update(), pk=pk)
        nxt = order.next_status
        if nxt is None:
            messages.error(request, "This order can't move to another stage.")
        else:
            order.status = nxt
            order.save(update_fields=["status", "updated_at"])
            messages.success(request, f"Order #{order.pk} is now “{order.get_status_display()}”.")
    return redirect("orders:detail", pk=pk)


@require_POST
@roles_required(STAFF)
def order_cancel(request, pk):
    with transaction.atomic():
        order = get_object_or_404(_scope(request.user).select_related(None).prefetch_related(None).select_for_update(), pk=pk)
        if not order.is_editable:
            messages.error(request, "Only orders still in “Received” can be cancelled.")
        else:
            order.status = Order.Status.CANCELLED
            order.save(update_fields=["status", "updated_at"])
            messages.success(request, f"Order #{order.pk} cancelled.")
    return redirect("orders:detail", pk=pk)


@roles_required(OWNER)
def order_delete(request, pk):
    order = get_object_or_404(_scope(request.user), pk=pk)
    if request.method == "POST":
        with transaction.atomic():
            order.delete()
        messages.success(request, f"Order #{pk} deleted.")
        return redirect("orders:list")
    ctx = {"order": order}
    ctx.update(role_flags(request.user))
    return render(request, "orders/order_confirm_delete.html", ctx)


@roles_required(STAFF)
def staff_dashboard(request):
    shop_orders = _scope(request.user)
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
    dashboard_stats = {
        "active": shop_orders.filter(status__in=active_statuses).count(),
        "ready": shop_orders.filter(status=Order.Status.READY).count(),
        "today_count": shop_orders.filter(created_at__gte=today_start).exclude(status=Order.Status.CANCELLED).count(),
    }
    in_progress = shop_orders.filter(status__in=in_progress_statuses).order_by("created_at")[:12]
    return render(
        request,
        "accounts/counter_staff_dashboard.html",
        {
            "shop": shop_of(request.user),
            "dashboard_stats": dashboard_stats,
            "in_progress": in_progress,
            "title": "Staff Dashboard",
        },
    )


@roles_required(OWNER)
def service_list(request):
    """Owner manages their shop's services and prices."""
    shop = shop_of(request.user)
    form = ServiceForm(shop=shop)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add":
            form = ServiceForm(request.POST, shop=shop)
            if form.is_valid():
                svc = form.save(commit=False)
                svc.shop = shop
                try:
                    with transaction.atomic():
                        svc.save()
                except IntegrityError:
                    form.add_error("name", "Service already exists.")
                    return render(request, "orders/service_list.html", {"services": Service.objects.filter(shop=shop), "form": form})
                messages.success(request, f"“{svc.name}” added.")
                return redirect("orders:services")
            messages.error(request, "Could not add service. Please check the errors below.")
        elif action in ("toggle", "price"):
            sid = request.POST.get("id", "")
            if not sid.isascii() or not sid.isdigit() or len(sid) > 18:
                raise Http404
            svc = get_object_or_404(Service, pk=int(sid), shop=shop)
            if action == "toggle":
                svc.is_active = not svc.is_active
                svc.save(update_fields=["is_active"])
                messages.success(request, f"“{svc.name}” is now {'active' if svc.is_active else 'hidden'}.")
                return redirect("orders:services")
            price_form = ServicePriceForm(request.POST)
            if price_form.is_valid():
                svc.price = price_form.cleaned_data["price"]
                svc.save(update_fields=["price"])
                messages.success(request, f"Price of “{svc.name}” updated to ₱{svc.price:.2f}.")
                return redirect("orders:services")
            messages.error(request, "Enter a valid price between ₱0.01 and ₱99,999.99.")
        else:
            messages.error(request, "Invalid service action.")
            return redirect("orders:services")
    return render(
        request,
        "orders/service_list.html",
        {"services": Service.objects.filter(shop=shop).order_by("name"), "form": form, **role_flags(request.user)},
    )
