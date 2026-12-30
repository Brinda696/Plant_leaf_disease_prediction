from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import *
from .forms import *
# FILE UPLOAD AND VIEW
from  django.core.files.storage import FileSystemStorage
# SESSION
from django.conf import settings
from .models import *
from ML import test
import os


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            # Check if the user is a shop first (this takes priority)
            try:
                shop = Shop.objects.get(user=user)
                # Shop users should be redirected based on their approval status
                if shop.status == 'approved':
                    return redirect('shop_dashboard')
                else:
                    # For pending or rejected shops, redirect to login or show appropriate message
                    messages.error(request, 'Shop account not approved yet')
                    return redirect('login')
            except Shop.DoesNotExist:
                # If not a shop, check user profile
                try:
                    profile = UserProfile.objects.get(user=user)
                    if profile.user_type == 'admin':
                        return redirect('admin_dashboard')
                    elif profile.user_type == 'user':
                        return redirect('user_dashboard')
                except UserProfile.DoesNotExist:
                    # For superusers or staff users, create an admin profile; for others, create user profile
                    if user.is_superuser or user.is_staff:
                        profile = UserProfile.objects.create(user=user, user_type='admin')
                        return redirect('admin_dashboard')
                    else:
                        # Default to user dashboard if no profile and not superuser
                        profile = UserProfile.objects.create(user=user, user_type='user')
                        return redirect('user_dashboard')
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'login.html')


def signup_view(request):
    if request.method == 'POST':
        user_type = request.POST.get('user_type', 'user')
        
        if user_type == 'shop':
            # Redirect to shop signup page for complete registration
            return redirect('shop_signup')
        else:
            # Process regular user registration
            form = UserRegistrationForm(request.POST)
            if form.is_valid():
                user = form.save()
                messages.success(request, 'Account created successfully')
                return redirect('login')
            else:
                messages.error(request, 'Please correct the errors below.')
                return render(request, 'signup.html', {'form': form})
    else:
        form = UserRegistrationForm()
    return render(request, 'signup.html', {'form': form})


def shop_signup_view(request):
    if request.method == 'POST':
        form = ShopRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Shop registration submitted successfully. Awaiting approval.')
            return redirect('login')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ShopRegistrationForm()
    return render(request, 'shop_signup.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


# Admin Views
@login_required
def admin_dashboard(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    shops = Shop.objects.all()
    # Exclude admin users from the user list
    admin_users = User.objects.filter(is_superuser=True)
    admin_profile_users = User.objects.filter(userprofile__user_type='admin')
    admin_user_ids = list(admin_users.values_list('id', flat=True)) + list(admin_profile_users.values_list('id', flat=True))
    users = User.objects.exclude(id__in=admin_user_ids)
    categories = Category.objects.all()
    complaints = Complaint.objects.filter(is_resolved=False)
    
    context = {
        'shops': shops,
        'users': users,
        'categories': categories,
        'complaints': complaints,
    }
    return render(request, 'admin_dashboard.html', context)


@login_required
def view_shops(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    pending_shops = Shop.objects.filter(status='pending')
    approved_shops = Shop.objects.filter(status='approved')
    rejected_shops = Shop.objects.filter(status='rejected')
    
    context = {
        'pending_shops': pending_shops,
        'approved_shops': approved_shops,
        'rejected_shops': rejected_shops,
    }
    return render(request, 'admin_view_shops.html', context)


@login_required
def approve_shop(request, shop_id):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    shop = get_object_or_404(Shop, id=shop_id)
    shop.status = 'approved'
    shop.save()
    messages.success(request, f'Shop {shop.shop_name} approved successfully')
    return redirect('view_shops')


@login_required
def reject_shop(request, shop_id):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    shop = get_object_or_404(Shop, id=shop_id)
    shop.status = 'rejected'
    shop.save()
    messages.success(request, f'Shop {shop.shop_name} rejected successfully')
    return redirect('view_shops')


@login_required
def category_management(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully')
            return redirect('category_management')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CategoryForm()
    
    categories = Category.objects.all()
    context = {
        'form': form,
        'categories': categories,
    }
    return render(request, 'admin_category_management.html', context)


@login_required
def edit_category(request, category_id):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.description = request.POST.get('description', '')
        category.save()
        messages.success(request, 'Category updated successfully')
        return redirect('category_management')
    
    context = {
        'category': category,
    }
    return render(request, 'admin_edit_category.html', context)


@login_required
def delete_category(request, category_id):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    category = get_object_or_404(Category, id=category_id)
    
    # Check if any plants are using this category before deletion
    if Plant.objects.filter(category=category).exists():
        messages.error(request, f'Cannot delete category "{category.name}" as it is being used by one or more plants.')
        return redirect('category_management')
    
    category_name = category.name
    category.delete()
    messages.success(request, f'Category "{category_name}" deleted successfully')
    return redirect('category_management')


@login_required
def view_users(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    # Exclude admin users from the user list
    admin_users = User.objects.filter(is_superuser=True)
    admin_profile_users = User.objects.filter(userprofile__user_type='admin')
    admin_user_ids = list(admin_users.values_list('id', flat=True)) + list(admin_profile_users.values_list('id', flat=True))
    users = User.objects.exclude(id__in=admin_user_ids)
    context = {
        'users': users,
    }
    return render(request, 'admin_view_users.html', context)


@login_required
def view_complaints(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    complaints = Complaint.objects.all()
    context = {
        'complaints': complaints,
    }
    return render(request, 'admin_view_complaints.html', context)


@login_required
def reply_complaint(request, complaint_id):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    complaint = get_object_or_404(Complaint, id=complaint_id)
    if request.method == 'POST':
        reply = request.POST['reply']
        complaint.reply = reply
        complaint.is_resolved = True
        complaint.save()
        messages.success(request, 'Reply sent successfully')
        return redirect('view_complaints')
    
    context = {
        'complaint': complaint,
    }
    return render(request, 'admin_reply_complaint.html', context)


@login_required
def view_reviews_admin(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    # Get all reviews
    reviews = Review.objects.all().order_by('-created_at')
    
    context = {
        'reviews': reviews,
    }
    return render(request, 'admin_view_reviews.html', context)


@login_required
def change_password_admin(request):
    # Check if user is an admin (either through UserProfile or superuser status)
    is_admin = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        if profile.user_type == 'admin':
            is_admin = True
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff
        if request.user.is_superuser or request.user.is_staff:
            # Create admin profile for superusers
            UserProfile.objects.create(user=request.user, user_type='admin')
            is_admin = True
    
    if not is_admin:
        # If user is not an admin, redirect to login
        messages.error(request, 'Access denied. Admin access required.')
        return redirect('login')
    
    if request.method == 'POST':
        current_password = request.POST['current_password']
        new_password = request.POST['new_password']
        confirm_password = request.POST['confirm_password']
        
        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match')
            return redirect('change_password_admin')
        
        if not request.user.check_password(current_password):
            messages.error(request, 'Current password is incorrect')
            return redirect('change_password_admin')
        
        request.user.set_password(new_password)
        request.user.save()
        login(request, request.user,backend='django.contrib.auth.backends.ModelBackend')  # Re-login with new password
        messages.success(request, 'Password changed successfully')
        return redirect('admin_dashboard')
    
    return render(request, 'admin_change_password.html')


# Shop Views
def shop_login_check(request):
    try:
        shop = Shop.objects.get(user=request.user)
        return shop
    except Shop.DoesNotExist:
        return None


@login_required
def shop_dashboard(request):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    plants = Plant.objects.filter(shop=shop)
    
    # Get orders for this shop's plants
    from django.db.models import Q
    shop_plant_ids = Plant.objects.filter(shop=shop).values_list('id', flat=True)
    orders = Order.objects.filter(items__plant_id__in=shop_plant_ids).distinct()
    
    # Keep existing bookings for appointments/services
    bookings = Booking.objects.filter(shop=shop)
    reviews = Review.objects.filter(shop=shop)
    
    context = {
        'shop': shop,
        'plants': plants,
        'bookings': orders,  # Using orders as bookings for plants
        'reviews': reviews,
    }
    return render(request, 'shop_dashboard.html', context)


@login_required
def shop_profile(request):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    if request.method == 'POST':
        shop.shop_name = request.POST['shop_name']
        shop.contact_number = request.POST['contact_number']
        shop.email = request.POST['email']
        shop.address = request.POST['address']
        shop.description = request.POST['description']
        shop.save()
        messages.success(request, 'Profile updated successfully')
        return redirect('shop_profile')
    
    context = {
        'shop': shop,
    }
    return render(request, 'shop_profile.html', context)


@login_required
def view_categories_shop(request):
    # Redirect to the new manage categories page
    return redirect('manage_shop_categories')


@login_required
def manage_shop_categories(request):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    if request.method == 'POST':
        category_name = request.POST.get('category_name')
        if category_name:
            # Check if category already exists
            category, created = Category.objects.get_or_create(name=category_name, defaults={'name': category_name})
            if created:
                messages.success(request, f'Category "{category_name}" created successfully')
            else:
                messages.warning(request, f'Category "{category_name}" already exists')
        else:
            messages.error(request, 'Category name is required')
        
        return redirect('manage_shop_categories')
    
    categories = Category.objects.all()
    context = {
        'categories': categories,
    }
    return render(request, 'shop_manage_categories.html', context)


@login_required
def edit_shop_category(request, category_id):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    # Note: Shops can't edit categories directly since categories are shared across all shops
    # This is a limitation of the current design where categories are global
    messages.error(request, 'Shops cannot edit categories. Only admins can edit categories.')
    return redirect('manage_shop_categories')



@login_required
def delete_shop_category(request, category_id):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    # Note: Shops can't delete categories directly since categories are shared across all shops
    # This is a limitation of the current design where categories are global
    messages.error(request, 'Shops cannot delete categories. Only admins can delete categories.')
    return redirect('manage_shop_categories')


@login_required
def plant_management(request):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    if request.method == 'POST':
        form = PlantForm(request.POST, request.FILES)
        if form.is_valid():
            plant = form.save(commit=False)
            plant.shop = shop
            plant.save()
            messages.success(request, 'Plant added successfully')
            return redirect('plant_management')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PlantForm()
    
    categories = Category.objects.all()
    plants = Plant.objects.filter(shop=shop)
    
    context = {
        'form': form,
        'categories': categories,
        'plants': plants,
    }
    return render(request, 'shop_plant_management.html', context)


@login_required
def view_bookings(request):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    # Get orders for this shop's plants
    from django.db.models import Q
    shop_plant_ids = Plant.objects.filter(shop=shop).values_list('id', flat=True)
    orders = Order.objects.filter(items__plant_id__in=shop_plant_ids).distinct()
    
    context = {
        'bookings': orders,
    }
    return render(request, 'shop_view_bookings.html', context)


@login_required
def view_reviews(request):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    reviews = Review.objects.filter(shop=shop)
    context = {
        'reviews': reviews,
    }
    return render(request, 'shop_view_reviews.html', context)


@login_required
def change_password_shop(request):
    if request.method == 'POST':
        current_password = request.POST['current_password']
        new_password = request.POST['new_password']
        confirm_password = request.POST['confirm_password']
        
        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match')
            return redirect('change_password_shop')
        
        if not request.user.check_password(current_password):
            messages.error(request, 'Current password is incorrect')
            return redirect('change_password_shop')
        
        request.user.set_password(new_password)
        request.user.save()
        login(request, request.user,backend='django.contrib.auth.backends.ModelBackend')  # Re-login with new password
        messages.success(request, 'Password changed successfully')
        return redirect('shop_dashboard')
    
    return render(request, 'shop_change_password.html')


@login_required
def update_order_status(request, order_id, status):
    shop = shop_login_check(request)
    if not shop:
        messages.error(request, 'Access denied. You are not registered as a shop.')
        return redirect('login')
    
    # Get the order and make sure it belongs to plants from this shop
    order = get_object_or_404(Order, id=order_id)
    
    # Check if this order contains plants from this shop
    shop_plant_ids = Plant.objects.filter(shop=shop).values_list('id', flat=True)
    order_plant_ids = order.items.values_list('plant_id', flat=True)
    
    # Check if there's any intersection between shop plants and order plants
    if not any(plant_id in shop_plant_ids for plant_id in order_plant_ids):
        messages.error(request, 'Access denied. This order does not contain plants from your shop.')
        return redirect('view_bookings')
    
    # Update order status
    order.order_status = status
    order.save()
    
    messages.success(request, f'Order #{order.id} status updated to {status}')
    return redirect('view_bookings')


# User Views
@login_required
def user_dashboard(request):
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff first
        if request.user.is_superuser or request.user.is_staff:
            # Create an admin profile for superusers
            profile = UserProfile.objects.create(user=request.user, user_type='admin')
            return redirect('admin_dashboard')
        # Create a default user profile if it doesn't exist
        profile = UserProfile.objects.create(user=request.user, user_type='user')
    
    if profile.user_type == 'admin':
        # If user is an admin, redirect to admin dashboard
        return redirect('admin_dashboard')
    elif profile.user_type != 'user':
        return redirect('login')
    
    shops = Shop.objects.filter(status='approved')
    categories = Category.objects.all()
    plants = Plant.objects.filter(shop__status='approved').order_by('-created_at')
    
    # Get cart items count
    cart_items_count = Cart.objects.filter(user=request.user).count()
    
    context = {
        'shops': shops,
        'categories': categories,
        'plants': plants,
        'cart_items_count': cart_items_count,
    }
    return render(request, 'user_dashboard.html', context)

@login_required
def predict(request):
    return render(request, 'userplant.html')


@login_required
def user_profile(request):
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        # Check if the user is a superuser/staff first
        if request.user.is_superuser or request.user.is_staff:
            # Create an admin profile for superusers
            profile = UserProfile.objects.create(user=request.user, user_type='admin')
            return redirect('admin_dashboard')
        # Create a default user profile if it doesn't exist
        profile = UserProfile.objects.create(user=request.user, user_type='user')
    
    if profile.user_type != 'user':
        return redirect('login')
    
    if request.method == 'POST':
        user_form_data = {
            'first_name': request.POST.get('first_name', ''),
            'last_name': request.POST.get('last_name', ''),
            'email': request.POST.get('email', ''),
        }
        profile_form_data = {
            'contact_number': request.POST.get('contact_number', ''),
            'address': request.POST.get('address', ''),
        }
        
        # Update user data
        request.user.first_name = user_form_data['first_name']
        request.user.last_name = user_form_data['last_name']
        request.user.email = user_form_data['email']
        request.user.save()
        
        # Update profile data
        profile.contact_number = profile_form_data['contact_number']
        profile.address = profile_form_data['address']
        profile.save()
        
        messages.success(request, 'Profile updated successfully')
        return redirect('user_profile')
    
    context = {
        'profile': profile,
    }
    return render(request, 'user_profile.html', context)


@login_required
def view_shops_user(request):
    shops = Shop.objects.filter(status='approved').prefetch_related('plants')
    context = {
        'shops': shops,
    }
    return render(request, 'user_view_shops.html', context)


@login_required
def view_categories_plants(request):
    categories = Category.objects.all()
    plants = Plant.objects.filter(shop__status='approved').order_by('-created_at')
    context = {
        'categories': categories,
        'plants': plants,
    }
    return render(request, 'user_view_categories_plants.html', context)


@login_required
def add_to_cart(request, plant_id):
    plant = get_object_or_404(Plant, id=plant_id)
    quantity = int(request.POST.get('quantity', 1))
    
    cart_item, created = Cart.objects.get_or_create(
        user=request.user,
        plant=plant,
        defaults={'quantity': quantity}
    )
    
    if not created:
        cart_item.quantity += quantity
        cart_item.save()
    
    messages.success(request, f'{plant.name} added to cart')
    return redirect('view_cart')


@login_required
def view_cart(request):
    cart_items = Cart.objects.filter(user=request.user)
    total = sum(item.plant.price * item.quantity for item in cart_items)
    
    # Calculate total price for each item
    from decimal import Decimal
    for item in cart_items:
        item.total_price = item.plant.price * item.quantity
    
    context = {
        'cart_items': cart_items,
        'total': total,
    }
    return render(request, 'user_view_cart.html', context)


@login_required
def update_cart(request, cart_item_id):
    cart_item = get_object_or_404(Cart, id=cart_item_id, user=request.user)
    
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        
        # Check if quantity is within stock limits
        if quantity > cart_item.plant.stock:
            messages.error(request, f'Quantity exceeds available stock. Only {cart_item.plant.stock} items available.')
            return redirect('view_cart')
        
        # Update quantity
        cart_item.quantity = quantity
        cart_item.save()
        messages.success(request, f'Cart updated for {cart_item.plant.name}')
    
    return redirect('view_cart')


@login_required
def remove_from_cart(request, cart_item_id):
    cart_item = get_object_or_404(Cart, id=cart_item_id, user=request.user)
    plant_name = cart_item.plant.name
    cart_item.delete()
    messages.success(request, f'{plant_name} removed from cart')
    return redirect('view_cart')


@login_required
def buy_now(request, plant_id=None):
    from decimal import Decimal
    if request.method == 'POST' and plant_id:
        plant = get_object_or_404(Plant, id=plant_id)
        quantity = int(request.POST.get('quantity', 1))
        # Add to cart temporarily for immediate purchase
        cart_item, created = Cart.objects.get_or_create(
            user=request.user,
            plant=plant,
            defaults={'quantity': quantity}
        )
        if not created:
            cart_item.quantity = quantity
            cart_item.save()
    
    cart_items = Cart.objects.filter(user=request.user)
    total = sum(item.plant.price * item.quantity for item in cart_items)
    
    # Calculate total price for each item
    for item in cart_items:
        item.total_price = item.plant.price * item.quantity
    
    if request.method == 'POST' and 'place_order' in request.POST:
        # Process the order
        shipping_address = request.POST.get('shipping_address', '')
        payment_method = request.POST.get('paymentMethod', 'Cash on Delivery')
        
        # Create order
        order = Order.objects.create(
            user=request.user,
            total_amount=total,
            shipping_address=shipping_address,
            order_status='pending'
        )
        
        # Create order items and update stock
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                plant=cart_item.plant,
                quantity=cart_item.quantity,
                price=cart_item.plant.price
            )
            
            # Update stock
            plant = cart_item.plant
            plant.stock -= cart_item.quantity
            plant.save()
        
        # Clear cart
        Cart.objects.filter(user=request.user).delete()
        
        messages.success(request, 'Order placed successfully!')
        return redirect('view_previous_orders')
    
    context = {
        'cart_items': cart_items,
        'total': total,
    }
    return render(request, 'user_buy_now.html', context)


@login_required
def view_previous_orders(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    # Calculate total price for each order item
    from decimal import Decimal
    for order in orders:
        for item in order.items.all():
            item.total_price = item.price * item.quantity
    
    context = {
        'orders': orders,
    }
    return render(request, 'user_view_previous_orders.html', context)


@login_required
def send_complaint(request):
    if request.method == 'POST':
        form = ComplaintForm(request.POST)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.user = request.user
            complaint.save()
            messages.success(request, 'Complaint sent successfully')
            return redirect('send_complaint')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ComplaintForm()
    
    shops = Shop.objects.all()
    complaints = Complaint.objects.filter(user=request.user)
    
    context = {
        'form': form,
        'shops': shops,
        'complaints': complaints,
    }
    return render(request, 'user_send_complaint.html', context)


@login_required
def send_app_review(request):
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.review_type = 'app'
            review.save()
            messages.success(request, 'App review submitted successfully')
            return redirect('send_app_review')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ReviewForm()
    
    reviews = Review.objects.filter(user=request.user, review_type='app')
    context = {
        'form': form,
        'reviews': reviews,
    }
    return render(request, 'user_send_app_review.html', context)


@login_required
def send_shop_review(request, shop_id):
    shop = get_object_or_404(Shop, id=shop_id)
    if request.method == 'POST':
        rating = request.POST['rating']
        comment = request.POST.get('comment', '')
        
        Review.objects.create(
            user=request.user,
            shop=shop,
            review_type='shop',
            rating=rating,
            comment=comment
        )
        messages.success(request, 'Shop review submitted successfully')
        return redirect('view_shops_user')
    
    context = {
        'shop': shop,
    }
    return render(request, 'user_send_shop_review.html', context)


@login_required
def change_password_user(request):
    if request.method == 'POST':
        current_password = request.POST['current_password']
        new_password = request.POST['new_password']
        confirm_password = request.POST['confirm_password']
        
        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match')
            return redirect('change_password_user')
        
        if not request.user.check_password(current_password):
            messages.error(request, 'Current password is incorrect')
            return redirect('change_password_user')
        
        request.user.set_password(new_password)
        request.user.save()
        login(request, request.user,backend='django.contrib.auth.backends.ModelBackend')  # Re-login with new password
        messages.success(request, 'Password changed successfully')
        return redirect('user_dashboard')
    
    return render(request, 'user_change_password.html')


# Public Views
def home(request):
    # Show featured plants, shops, and categories
    featured_plants = Plant.objects.all()[:8]
    featured_shops = Shop.objects.filter(status='approved')[:4]
    categories = Category.objects.all()
    
    context = {
        'featured_plants': featured_plants,
        'featured_shops': featured_shops,
        'categories': categories,
    }
    return render(request, 'home.html', context)

def addfile(request):
    ctx = {
        'result': None, 'confidence': None,
        'severity': None, 'affected_pct': None,
        'sev_color': None, 'sev_desc': None,
        'fertilizer': None,
    }
    if request.method == "POST":
        userid = 1
        file = request.FILES['upload']
        input_test_folder = os.path.join(settings.MEDIA_ROOT, "paddy")

        # Ensure folder exists
        os.makedirs(input_test_folder, exist_ok=True)

        # Remove old test image if present
        old_path = os.path.join(input_test_folder, "test.jpg")
        try:
            if os.path.exists(old_path):
                os.remove(old_path)
        except Exception:
            pass

        # Save uploaded file as test.jpg
        fs = FileSystemStorage(location=input_test_folder)
        media_file = fs.save("test.jpg", file)

        # Run prediction — returns rich dict
        pred = test.predict(input_test_folder, "paddy")

        ctx['result']       = pred.get('label')
        ctx['confidence']   = pred.get('confidence')
        ctx['severity']     = pred.get('severity')
        ctx['affected_pct'] = pred.get('affected_pct')
        ctx['sev_color']    = pred.get('sev_color')
        ctx['sev_desc']     = pred.get('sev_desc')
        ctx['fertilizer']   = pred.get('fertilizer')

        try:
            ins = fileupload(userid=userid, file=media_file, result=ctx['result'])
            ins.save()
        except Exception:
            pass

    return render(request, 'result.html', ctx)




def addfile_mango(request):
    if request.method=="POST":
        userid=request.session['uid'] 
        test_file=request.FILES['mango']
        input_test_folder =os.path.join(settings.MEDIA_ROOT,"mango")

        try:
            os.remove(os.path.join(input_test_folder,"test.jpg"))
            fs =FileSystemStorage(location = input_test_folder)
            media_file=fs.save("test.jpg",test_file)
        except:
            pass

        # fs =FileSystemStorage(location = input_test_folder)
        # fs.save("test.jpg",test_file)
        # media_file = fs.save("test.jpg",test_file)
        # K.clear_session()

        
        result = test.predict(input_test_folder,"mango")

        ins=fileupload(userid=userid,file=test_file,result=result)
        ins.save()
        return render(request,'result.html',{'result':result})