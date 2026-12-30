from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile, Shop, Category, Plant, Complaint, Review, Booking


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    contact_number = forms.CharField(max_length=15, required=False)
    USER_TYPE_CHOICES = [
        ('user', 'User'),
        ('shop', 'Shop'),
    ]
    user_type = forms.ChoiceField(choices=USER_TYPE_CHOICES, initial='user')

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            # Create appropriate profile based on user_type
            user_type = self.cleaned_data['user_type']
            if user_type == 'shop':
                # Create shop profile with pending status
                Shop.objects.create(
                    user=user,
                    shop_name='',
                    contact_number='',
                    email=user.email,
                    address='',
                    description='',
                    status='pending'
                )
            else:
                # Create user profile
                user_profile = UserProfile.objects.create(user=user, user_type=user_type)
                # Save contact number to user profile
                user_profile.contact_number = self.cleaned_data.get('contact_number', '')
                user_profile.save()
        return user


class ShopRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    shop_name = forms.CharField(max_length=200)
    contact_number = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)
    description = forms.CharField(widget=forms.Textarea, required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            # Create Shop
            Shop.objects.create(
                user=user,
                shop_name=self.cleaned_data['shop_name'],
                contact_number=self.cleaned_data['contact_number'],
                email=self.cleaned_data['email'],
                address=self.cleaned_data['address'],
                description=self.cleaned_data['description'],
                status='pending'
            )
        return user


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['contact_number', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class ShopProfileForm(forms.ModelForm):
    class Meta:
        model = Shop
        fields = ['shop_name', 'contact_number', 'email', 'address', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class PlantForm(forms.ModelForm):
    class Meta:
        model = Plant
        fields = ['name', 'category', 'description', 'price', 'stock', 'image']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['subject', 'description', 'shop']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }
        labels = {
            'shop': 'Related Shop (Optional)',
        }


class ReviewForm(forms.ModelForm):
    RATING_CHOICES = [
        (1, '1 Star'),
        (2, '2 Stars'),
        (3, '3 Stars'),
        (4, '4 Stars'),
        (5, '5 Stars'),
    ]
    rating = forms.ChoiceField(choices=RATING_CHOICES, widget=forms.Select())

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3}),
        }


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['booking_date', 'booking_time', 'service_type', 'description']
        widgets = {
            'booking_date': forms.DateInput(attrs={'type': 'date'}),
            'booking_time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, initial=1)


class OrderForm(forms.Form):
    shipping_address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}))