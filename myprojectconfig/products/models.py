from django.db import models
from django.utils.text import slugify
from django.core.validators import FileExtensionValidator

# Create your models here.
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')

    description = models.TextField()
    image = models.ImageField(upload_to='product_images/', blank=True, null=True,)
    validators=[
        FileExtensionValidator(
            allowed_extensions=("jpg", "jpeg", "png", "webp")
        )
    ]

    is_available = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class ProductSize(models.Model):

    class SizeChoices(models.TextChoices):
        SMALL = "300ML", "300ml"
        MEDIUM = "500ML", "500ml"
        LARGE = "1L", "1 Litre"

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="sizes"
    )

    size = models.CharField(
        max_length=10,
        choices=SizeChoices.choices
    )

    price = models.DecimalField(max_digits=10, decimal_places=2)

    is_available = models.BooleanField(default=True)

    class Meta:
        unique_together = ("product", "size")

    def __str__(self):
        return f"{self.product.name} - {self.size}"

validators=[
    FileExtensionValidator(
        allowed_extensions=["jpg", "jpeg", "png", "webp"]
    )
]