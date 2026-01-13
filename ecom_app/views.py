
from django.http.response import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Q
from .models import Category, Product, Cart, CartItem, Order, OrderItem

def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, created = Cart.objects.get_or_create(session_key=session_key)
    return cart

def home(request):
    categories = Category.objects.all()
    featured_products = Product.objects.filter(available=True)[:8]
    return render(request, 'ecom-app/home.html', {
        'categories': categories,
        'featured_products': featured_products
    })

def product_list(request):
    products = Product.objects.filter(available=True)
    category_slug = request.GET.get('category')
    query = request.GET.get('q')
    
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    
    categories = Category.objects.all()
    return render(request, 'ecom-app/product_list.html', {
        'products': products,
        'categories': categories
    })

def live_product_search(request):
    products = Product.objects.filter(available=True)

    query = request.GET.get("q")
    category_slug = request.GET.get("category")

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "ecom-app/partials/product_grid.html",
        {"products": products}
    )

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, available=True)
    return render(request, 'ecom-app/product_detail.html', {'product': product})

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = get_or_create_cart(request)
    
    # Check stock availability
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )
    
    if not created:
        if cart_item.quantity < product.stock:
            cart_item.quantity += 1
            cart_item.save()
        else:
            messages.error(request, 'Not enough stock available')
            return redirect('product_detail', slug=product.slug)
    elif product.stock < 1:
        cart_item.delete()
        messages.error(request, 'Product out of stock')
        return redirect('product_detail', slug=product.slug)
    
    messages.success(request, f'{product.name} added to cart!')
    return redirect('cart_detail')

def cart_detail(request):
    cart = get_or_create_cart(request)
    return render(request, 'ecom-app/cart.html', {'cart': cart})

def update_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id)
    cart = get_or_create_cart(request)
    
    # Security check: ensure the cart item belongs to the user's cart
    if cart_item.cart != cart:
        messages.error(request, 'Invalid cart item')
        return redirect('cart_detail')
    
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > 0:
            if quantity <= cart_item.product.stock:
                cart_item.quantity = quantity
                cart_item.save()
            else:
                messages.error(request, 'Not enough stock available')
        else:
            cart_item.delete()
    
    return redirect('cart_detail')

def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id)
    cart = get_or_create_cart(request)
    
    # Security check: ensure the cart item belongs to the user's cart
    if cart_item.cart != cart:
        messages.error(request, 'Invalid cart item')
        return redirect('cart_detail')
    
    cart_item.delete()
    messages.success(request, 'Item removed from cart')
    return redirect('cart_detail')

def checkout(request):
    cart = get_or_create_cart(request)
    
    if not cart.items.exists():
        messages.warning(request, 'Your cart is empty')
        return redirect('product_list')
    if not request.user.is_authenticated:
         return redirect('login')
    if request.method == 'POST':
        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            first_name=request.POST['first_name'],
            last_name=request.POST['last_name'],
            email=request.POST['email'],
            address=request.POST['address'],
            city=request.POST['city'],
            postal_code=request.POST['postal_code'],
            total_price=cart.get_total_price()
        )
        
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                price=item.product.price,
                quantity=item.quantity
            )
            
            # Update stock
            item.product.stock -= item.quantity
            item.product.save()
        
        cart.items.all().delete()
        messages.success(request, f'Order #{order.id} placed successfully!')
        return redirect('order_detail', order_id=order.id)
    
    return render(request, 'ecom-app/checkout.html', {'cart': cart})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'ecom-app/order_detail.html', {'order': order})

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'ecom-app/order_history.html', {'orders': orders})

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def product_image(request, product_id):
    """Serve product image from database"""
    product = get_object_or_404(Product, id=product_id)
    
    if product.image_data:
        return HttpResponse(
            product.image_data,
            content_type=product.image_mime_type
        )
    else:
        # Return a placeholder or 404
        return HttpResponse(status=404)