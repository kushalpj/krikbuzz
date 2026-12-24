"""CustomUser: a person who logs in with email. The role is "fan" or "admin"."""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    def create_user(self, email, password, name, **extra):
        user = self.model(email=email.strip().lower(), name=name.strip(), **extra)
        user.set_password(password)  # stores a secure hash, never the real password
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, name, **extra):
        """Used by: python manage.py createsuperuser"""
        extra.update(role=CustomUser.ADMIN, is_superuser=True)
        return self.create_user(email, password, name, **extra)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    FAN = "fan"
    ADMIN = "admin"

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=60)
    role = models.CharField(max_length=5, choices=[(FAN, "Fan"), (ADMIN, "Admin")], default=FAN)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        constraints = [models.UniqueConstraint(Lower("email"), name="unique_email_any_case")]
