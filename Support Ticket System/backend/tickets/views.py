from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .classify import classify_with_llm, classify_fallback
from .models import Ticket
from .serializers import TicketSerializer


@api_view(["GET", "POST"])
def ticket_list_create(request):
    if request.method == "GET":
        qs = Ticket.objects.all().order_by("-created_at")
        category = request.query_params.get("category", "").strip()
        priority = request.query_params.get("priority", "").strip()
        status_filter = request.query_params.get("status", "").strip()
        search = request.query_params.get("search", "").strip()
        if category:
            qs = qs.filter(category=category)
        if priority:
            qs = qs.filter(priority=priority)
        if status_filter:
            qs = qs.filter(status=status_filter)
        if search:
            qs = qs.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        serializer = TicketSerializer(qs, many=True)
        return Response(serializer.data)
    if request.method == "POST":
        serializer = TicketSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)


@api_view(["GET", "PATCH"])
def ticket_detail(request, pk):
    try:
        ticket = Ticket.objects.get(pk=pk)
    except Ticket.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)
    if request.method == "GET":
        serializer = TicketSerializer(ticket)
        return Response(serializer.data)
    if request.method == "PATCH":
        serializer = TicketSerializer(ticket, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)


@api_view(["GET"])
def ticket_stats(request):
    """Aggregated statistics using database-level aggregation only."""
    from django.db.models import Min

    total_tickets = Ticket.objects.count()
    open_tickets = Ticket.objects.filter(status="open").count()

    # Avg tickets per day: total / days since first ticket (DB aggregation for min date)
    first_created = Ticket.objects.aggregate(Min("created_at"))["created_at__min"]
    if first_created:
        days = max(1, (timezone.now() - first_created).days)
        avg_tickets_per_day = round(total_tickets / days, 1)
    else:
        avg_tickets_per_day = 0.0

    # Priority breakdown: single query with aggregation
    priority_breakdown = dict(
        Ticket.objects.values("priority").annotate(cnt=Count("id")).values_list("priority", "cnt")
    )
    for p in ["low", "medium", "high", "critical"]:
        priority_breakdown.setdefault(p, 0)

    # Category breakdown: single query with aggregation
    category_breakdown = dict(
        Ticket.objects.values("category").annotate(cnt=Count("id")).values_list("category", "cnt")
    )
    for c in ["billing", "technical", "account", "general"]:
        category_breakdown.setdefault(c, 0)

    return Response({
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "avg_tickets_per_day": avg_tickets_per_day,
        "priority_breakdown": priority_breakdown,
        "category_breakdown": category_breakdown,
    })


@api_view(["POST"])
def ticket_classify(request):
    """Suggest category and priority from description (LLM or fallback)."""
    description = (request.data.get("description") or "").strip()
    if not description:
        return Response(
            {"suggested_category": "general", "suggested_priority": "medium"},
            status=status.HTTP_200_OK,
        )
    result = classify_with_llm(description)
    if result is None:
        result = classify_fallback(description)
    return Response(result, status=status.HTTP_200_OK)
