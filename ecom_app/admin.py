
from django.contrib import admin
from django import forms
from .models import Category, Product, Cart, CartItem, Order, OrderItem
from django.utils.html import format_html

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}

class ProductAdminForm(forms.ModelForm):
    """Custom form to add image upload field"""
    product_image = forms.ImageField(required=False, label='Upload Image')
    
    class Meta:
        model = Product
        fields = '__all__'

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ['name', 'category', 'price', 'stock', 'available', 'image_preview']
    list_filter = ['available', 'created', 'updated', 'category']
    list_editable = ['price', 'stock', 'available']
    prepopulated_fields = {'slug': ('name',)}
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('category', 'name', 'slug', 'description', 'price')
        }),
        ('Image', {
            'fields': ('product_image', 'image_preview')
        }),
        ('Inventory', {
            'fields': ('stock', 'available')
        }),
    )
    
    readonly_fields = ['image_preview']
    
    def image_preview(self, obj):
        """Show image preview in admin"""
        if obj and obj.image_data:
            img_data = obj.get_image_base64()
            return format_html('<img src="{}" style="max-width: 200px; max-height: 200px; border: 1px solid #ddd; border-radius: 4px;" />', img_data)
        return "No image uploaded yet"
    image_preview.short_description = 'Current Image'
    
    def save_model(self, request, obj, form, change):
        """Handle image upload when saving"""
        if 'product_image' in request.FILES:
            image_file = request.FILES['product_image']
            obj.save_image_from_file(image_file)
        super().save_model(request, obj, form, change)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'email', 'status', 'total_price', 'created']
    list_filter = ['status', 'created']
    inlines = [OrderItemInline]