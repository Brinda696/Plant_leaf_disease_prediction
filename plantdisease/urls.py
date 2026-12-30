from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    # Public URLs
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.signup_view, name='signup'),
    path('shop/signup/', views.shop_signup_view, name='shop_signup'),
    path('addfile', views.addfile, name='addfile'),
    path('predict', views.predict, name='predict'),   
    
    # Admin URLs
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/shops/', views.view_shops, name='view_shops'),
    path('dashboard/shop/approve/<int:shop_id>/', views.approve_shop, name='approve_shop'),
    path('dashboard/shop/reject/<int:shop_id>/', views.reject_shop, name='reject_shop'),
    path('dashboard/categories/', views.category_management, name='category_management'),
    path('dashboard/categories/edit/<int:category_id>/', views.edit_category, name='edit_category'),
    path('dashboard/categories/delete/<int:category_id>/', views.delete_category, name='delete_category'),
    path('dashboard/users/', views.view_users, name='view_users'),
    path('dashboard/complaints/', views.view_complaints, name='view_complaints'),
    path('dashboard/complaint/reply/<int:complaint_id>/', views.reply_complaint, name='reply_complaint'),
    path('dashboard/reviews/', views.view_reviews_admin, name='view_reviews_admin'),
    path('dashboard/change-password/', views.change_password_admin, name='change_password_admin'),
    
    # Shop URLs
    path('shop/dashboard/', views.shop_dashboard, name='shop_dashboard'),
    path('shop/profile/', views.shop_profile, name='shop_profile'),
    path('shop/categories/', views.view_categories_shop, name='view_categories_shop'),
    path('shop/categories/manage/', views.manage_shop_categories, name='manage_shop_categories'),
    path('shop/categories/edit/<int:category_id>/', views.edit_shop_category, name='edit_shop_category'),
    path('shop/categories/delete/<int:category_id>/', views.delete_shop_category, name='delete_shop_category'),
    path('shop/plants/', views.plant_management, name='plant_management'),
    path('shop/bookings/', views.view_bookings, name='view_bookings'),
    path('shop/reviews/', views.view_reviews, name='view_reviews'),
    path('shop/change-password/', views.change_password_shop, name='change_password_shop'),
    path('shop/order/update/<int:order_id>/<str:status>/', views.update_order_status, name='update_order_status'),
    
    # User URLs
    path('user/dashboard/', views.user_dashboard, name='user_dashboard'),
    path('user/profile/', views.user_profile, name='user_profile'),
    path('user/shops/', views.view_shops_user, name='view_shops_user'),
    path('user/plants/', views.view_categories_plants, name='view_categories_plants'),
    path('user/cart/add/<int:plant_id>/', views.add_to_cart, name='add_to_cart'),
    path('user/cart/', views.view_cart, name='view_cart'),
    path('user/cart/update/<int:cart_item_id>/', views.update_cart, name='update_cart'),
    path('user/cart/remove/<int:cart_item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('user/buy-now/', views.buy_now, name='buy_now'),
    path('user/buy-now/<int:plant_id>/', views.buy_now, name='buy_now_single'),
    path('user/orders/', views.view_previous_orders, name='view_previous_orders'),
    path('user/complaint/', views.send_complaint, name='send_complaint'),
    path('user/review/app/', views.send_app_review, name='send_app_review'),
    path('user/review/shop/<int:shop_id>/', views.send_shop_review, name='send_shop_review'),
    path('user/change-password/', views.change_password_user, name='change_password_user'),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
