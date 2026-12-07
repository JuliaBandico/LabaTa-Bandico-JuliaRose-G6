from decimal import Decimal

from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import Order, OrderItem, Service
from .permissions import CUSTOMER

User = get_user_model()


class OrderForm(forms.ModelForm):
    customer = forms.ModelChoiceField(queryset=User.objects.none(), label="Customer")
    cash_rendered = forms.DecimalField(
        min_value=Decimal("0.00"), max_digits=10, decimal_places=2, label="Cash rendered (₱)"
    )

    class Meta:
        model = Order
        fields = ["customer", "notes", "cash_rendered"]

    def __init__(self, *args, shop=None, formset=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.shop = shop
        self.formset = formset
        if shop is not None:
            self.fields["customer"].queryset = User.objects.filter(
                is_active=True, profile__role=CUSTOMER, profile__shop=shop
            ).order_by("username")

    def clean_notes(self):
        return (self.cleaned_data.get("notes") or "").strip()

    def clean(self):
        cleaned_data = super().clean()
        if self.instance.pk and not self.instance.is_editable:
            raise forms.ValidationError("Only orders still in “Received” can be edited.")

        cash_rendered = cleaned_data.get("cash_rendered")
        if cash_rendered is not None and self.formset is not None and self.formset.is_valid():
            total = Decimal("0.00")
            for form in self.formset.forms:
                if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                    continue
                service = form.cleaned_data.get("service")
                quantity = form.cleaned_data.get("quantity")
                if service is not None and quantity:
                    total += form.effective_price * quantity

            self.instance.total = total
            if total > Decimal("99999999.99"):
                self.add_error("cash_rendered", "Order total exceeds the supported amount.")
            if cash_rendered < total:
                self.add_error("cash_rendered", f"Cash is short. Total is ₱{total:.2f}.")

        return cleaned_data


class ItemForm(forms.ModelForm):
    service = forms.ModelChoiceField(queryset=Service.objects.none())
    quantity = forms.IntegerField(min_value=1, max_value=50)

    class Meta:
        model = OrderItem
        fields = ["service", "quantity"]

    def __init__(self, *args, shop=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.shop = shop
        if shop is not None:
            q = Q(is_active=True)
            if self.instance.pk and self.instance.service_id:
                q |= Q(pk=self.instance.service_id)
            self.fields["service"].queryset = Service.objects.filter(q, shop=shop).order_by("name")
        self.original_service = self.instance.service_id
        self.original_price = self.instance.unit_price

    @property
    def effective_price(self):
        service = self.cleaned_data["service"]
        if self.instance.pk and service.pk == self.original_service:
            return self.original_price
        return service.price

    def save(self, commit=True):
        item = super().save(commit=False)
        item.unit_price = self.effective_price
        if commit:
            item.save()
        return item


class BaseItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        expected = set(self.get_queryset().values_list("pk", flat=True))
        submitted = [f.cleaned_data.get("id") for f in self.initial_forms]
        if (self.initial_form_count() != len(expected) or
                any(item is None for item in submitted) or
                {item.pk for item in submitted} != expected or
                len(submitted) != len(expected) or
                any(f.cleaned_data.get("id") for f in self.extra_forms)):
            raise forms.ValidationError("Invalid item records. Reload the order and try again.")
        seen, count = set(), 0
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                continue
            svc = form.cleaned_data.get("service")
            if svc is None:
                continue
            count += 1
            if svc in seen:
                raise forms.ValidationError(f"“{svc.name}” is listed twice. Combine it into one line.")
            seen.add(svc)
        if count == 0:
            raise forms.ValidationError("Add at least one item to the order.")


ItemFormSet = inlineformset_factory(
    Order, OrderItem, form=ItemForm, formset=BaseItemFormSet, extra=2, can_delete=True, max_num=100, validate_max=True, absolute_max=120
)


class ServiceForm(forms.ModelForm):
    price = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_value=Decimal("99999.99"),
        max_digits=8,
        decimal_places=2,
    )

    class Meta:
        model = Service
        fields = ["name", "price"]

    def __init__(self, *args, shop=None, **kwargs):
        self.shop = shop
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = (self.cleaned_data.get("name") or "").strip()
        if not name:
            raise forms.ValidationError("Service name is required.")
        dup = Service.objects.filter(shop=self.shop, name__iexact=name).exclude(pk=self.instance.pk)
        if dup.exists():
            raise forms.ValidationError("You already have a service with this name.")
        return name


class ServicePriceForm(forms.Form):
    price = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_value=Decimal("99999.99"),
        max_digits=8,
        decimal_places=2,
    )
