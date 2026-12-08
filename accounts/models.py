from django.core.validators import RegexValidator
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


phone_validator = RegexValidator(
    regex=r'^[\d\s+\-()]{7,15}$',
    message="Enter a valid contact number (7 to 15 digits/characters: digits, spaces, +, -, parentheses).",
)

class Shop(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)  # False = subscription ended
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('counter_staff', 'Counter_staff'),
        ('shop_owner', 'Shop_owner'),
        ('admin', 'Admin'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')  # keep your existing default
    shop = models.ForeignKey('Shop', null=True, blank=True, on_delete=models.SET_NULL, related_name='members')
    contact_number = models.CharField(max_length=15, blank=True, null=True, validators=[phone_validator])
    profile_photo = models.ImageField(upload_to='profile_photos/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

# Automatically create or update the UserProfile when a User is created/saved
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
    else:
        UserProfile.objects.get_or_create(user=instance)

class StoredMedia(models.Model):
    """Profile image bytes kept in the same persistent database."""
    name = models.CharField(max_length=255, primary_key=True)
    data = models.BinaryField(editable=False)
