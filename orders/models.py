import secrets
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Service(models.Model):
    """Priced item sold at one shop: a wash load, detergent, Downy, etc."""
    shop = models.ForeignKey("accounts.Shop", null=True, on_delete=models.CASCADE, related_name="services")
    name = models.CharField(max_length=80)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("99999.99"))],
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["shop", "name"], name="uniq_service_per_shop"), models.CheckConstraint(condition=models.Q(price__gte=Decimal("0.01"), price__lte=Decimal("99999.99")), name="valid_service_price")]

    def clean(self):
        super().clean()
        if not (self.name or "").strip():
            raise ValidationError({"name": "Service name cannot be blank."})

    def __str__(self):
        return f"{self.name} (₱{self.price})"


class Order(models.Model):
    class Status(models.TextChoices):
        RECEIVED = "received", "Received"
        WASHING = "washing", "Washing"
        DRYING = "drying", "Drying"
        FOLDING = "folding", "Folding"
        READY = "ready", "Ready for pickup"
        CLAIMED = "claimed", "Claimed"
        CANCELLED = "cancelled", "Cancelled"

    FLOW = [Status.RECEIVED, Status.WASHING, Status.DRYING, Status.FOLDING, Status.READY, Status.CLAIMED]

    shop = models.ForeignKey("accounts.Shop", null=True, on_delete=models.PROTECT, related_name="orders")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders_created")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RECEIVED)
    notes = models.CharField(max_length=255, blank=True)
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    cash_rendered = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    claim_code = models.CharField(max_length=8, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(total__gte=0, cash_rendered__gte=models.F("total")), name="valid_order_payment"),
            models.CheckConstraint(condition=models.Q(status__in=["received", "washing", "drying", "folding", "ready", "claimed", "cancelled"]), name="valid_order_status"),
        ]

    def __str__(self):
        return f"Order #{self.pk} – {self.customer}"

    def clean(self):
        super().clean()
        if self.shop_id and self.customer_id:
            cust_profile = getattr(self.customer, "profile", None)
            if cust_profile and cust_profile.shop_id != self.shop_id:
                raise ValidationError({"customer": "Customer must belong to the same shop as the order."})
        if self.cash_rendered is not None and self.total is not None and self.total > 0:
            if self.cash_rendered < self.total:
                raise ValidationError({"cash_rendered": f"Cash rendered cannot be less than total (₱{self.total:.2f})."})

    @property
    def change(self):
        return self.cash_rendered - self.total

    @property
    def is_editable(self):
        return self.status == self.Status.RECEIVED

    @property
    def next_status(self):
        if self.status not in self.FLOW:
            return None
        i = self.FLOW.index(self.status)
        if i + 1 >= len(self.FLOW):
            return None
        return self.FLOW[i + 1]

    @property
    def next_status_label(self):
        nxt = self.next_status
        return nxt.label if nxt is not None else ""

    def recalc_total(self):
        self.total = sum((i.subtotal for i in OrderItem.objects.filter(order=self)), Decimal("0.00"))

    def save(self, *args, **kwargs):
        if not self.claim_code:
            self.claim_code = self._new_code()
        super().save(*args, **kwargs)

    @classmethod
    def _new_code(cls):
        while True:
            code = secrets.token_hex(3).upper()
            if not cls.objects.filter(claim_code=code).exists():
                return code


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(50)])
    unit_price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        editable=False,
        validators=[MinValueValidator(Decimal("0.01"))],
    )

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gte=1, quantity__lte=50, unit_price__gt=0), name="valid_order_item")]

    def clean(self):
        super().clean()
        if self.order_id and self.service_id and self.order.shop_id != self.service.shop_id:
            raise ValidationError({"service": "Service must belong to the order's shop."})

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.service.price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity} × {self.service.name}"
