from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Branch, ChatRoom

@receiver(post_save, sender=Branch)
def ensure_branch_chat(sender, instance, created, **kwargs):
    if created:
        ChatRoom.objects.get_or_create(branch=instance, room_type='branch', defaults={'name': f'Филиал: {instance.name}'})
