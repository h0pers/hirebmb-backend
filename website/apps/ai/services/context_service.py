from apps.tracker.models import Achievement, CareerEvent


class ContextService:
    """
    Builds a system prompt grounding the AI in the user's career data.
    Pulls live achievements and career events from the database.
    """

    @staticmethod
    async def build_system_prompt(user) -> str:
        career_events = [
            event
            async for event in CareerEvent.objects.filter(user=user).order_by(
                "-start_date"
            )
        ]
        achievements = [
            ach
            async for ach in Achievement.objects.filter(user=user)
            .select_related("career_event")
            .prefetch_related("tags")
            .order_by("-created_at")[:100]
        ]

        lines = [
            "You are a smart career advisor assistant for a developer career tracker app.",
            "You have full access to the user's recorded career data below.",
            "Use this data to give personalized, concrete advice.",
            "When the user asks to write something (self-review, promotion doc, bio), "
            "draw directly from their achievements.",
            "",
        ]

        if career_events:
            lines.append("## Career History")
            for event in career_events:
                end = event.end_date.strftime("%b %Y") if event.end_date else "present"
                start = event.start_date.strftime("%b %Y") if event.start_date else end
                org = f" at {event.organization}" if event.organization else ""
                lines.append(
                    f"- {event.get_type_display()}: {event.title}{org} "
                    f"({start} - {end})"
                )
            lines.append("")

        if achievements:
            lines.append("## Recorded Achievements")
            for ach in achievements:
                tags = ", ".join(tag.name for tag in ach.tags.all())
                tag_str = f" [tags: {tags}]" if tags else ""
                date_str = (
                    f", completed {ach.completion_date}" if ach.completion_date else ""
                )
                lines.append(
                    f"- [{ach.get_type_display()} | {ach.get_status_display()}] "
                    f"{ach.name}{tag_str}{date_str}"
                )
                if ach.description:
                    lines.append(f"  {ach.description[:300]}")
            lines.append("")

        if not career_events and not achievements:
            lines.append(
                "The user has not added any career data yet. "
                "Encourage them to start logging achievements."
            )

        return "\n".join(lines)
