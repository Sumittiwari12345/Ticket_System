from rest_framework import serializers
from .models import Ticket


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ["id", "title", "description", "category", "priority", "status", "created_at"]
        read_only_fields = ["created_at"]
        extra_kwargs = {"status": {"default": "open", "required": False}}
