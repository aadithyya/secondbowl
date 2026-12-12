from django.db import models
class Verification(models.TextChoices):
    PENDING = "PENDING"; VERIFIED = "VERIFIED"; REJECTED = "REJECTED"
