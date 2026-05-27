from django.db.models import Case, When, Value, IntegerField


def get_sorted_participants(project):
    return project.participants.annotate(
        is_owner_order=Case(
            When(id=project.owner.id, then=Value(0)),
            default=Value(1),
            output_field=IntegerField(),
        )
    ).order_by("is_owner_order", "id")
