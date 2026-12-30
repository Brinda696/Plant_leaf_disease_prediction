from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from .models import UserProfile


class CustomUserBackend(ModelBackend):
    """
    Custom authentication backend that handles different user types
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            user = User.objects.get(username=username)
            if user.check_password(password):
                # Check if the user has a profile
                try:
                    profile = UserProfile.objects.get(user=user)
                    # You can add additional checks here if needed
                    return user
                except UserProfile.DoesNotExist:
                    # User doesn't have a profile, but still return the user
                    return user
        except User.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None