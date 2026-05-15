import base64
from datetime import date
from typing import Self

from pydantic import BaseModel, model_validator

from apps.ai.client import get_async_client, get_model
from apps.tracker.models import Achievement, CareerEvent

_ACHIEVEMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "description": {"type": "string"},
        "type": {
            "type": "string",
            "enum": Achievement.Type.values,
        },
        "status": {
            "type": "string",
            "enum": Achievement.Status.values,
        },
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Relevant skill or technology tags.",
        },
        "completion_date": {
            "type": ["string", "null"],
            "format": "date",
            "description": "ISO YYYY-MM-DD. Null if status is not completed or the exact date is unknown.",
        },
    },
    "required": ["name", "description", "type", "status", "tags", "completion_date"],
    "additionalProperties": False,
}

_CV_TOOL = {
    "name": "extract_cv",
    "description": "Extract career events and achievements from a CV or resume.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "career_events": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "organization": {"type": "string"},
                        "type": {
                            "type": "string",
                            "enum": CareerEvent.Type.values,
                        },
                        "start_date": {
                            "type": ["string", "null"],
                            "format": "date",
                            "description": "ISO YYYY-MM-DD. Null if unknown.",
                        },
                        "end_date": {
                            "type": ["string", "null"],
                            "format": "date",
                            "description": "ISO YYYY-MM-DD. Null for current roles or unknown end dates.",
                        },
                        "achievements": {
                            "type": "array",
                            "items": _ACHIEVEMENT_SCHEMA,
                            "description": "Achievements and accomplishments from this specific role or period.",
                        },
                    },
                    "required": [
                        "title",
                        "organization",
                        "type",
                        "start_date",
                        "end_date",
                        "achievements",
                    ],
                    "additionalProperties": False,
                },
            },
            "unassigned_achievements": {
                "type": "array",
                "items": _ACHIEVEMENT_SCHEMA,
                "description": "Achievements that cannot be attributed to any specific career event (e.g. standalone certifications, personal projects).",
            },
        },
        "required": ["career_events", "unassigned_achievements"],
        "additionalProperties": False,
    },
}

_PROMPT = """
Extract all career events (jobs, education, freelance, etc.) and notable achievements
from this CV. For achievements, be specific: pull out concrete accomplishments, projects,
certifications, skills demonstrated, and milestones. Infer type and status from context.
Nest each achievement under the career event it belongs to. Only use unassigned_achievements
for items that cannot be linked to any specific career event. Always emit full ISO dates
(YYYY-MM-DD); if only the year or month is known, pick the 1st of January / 1st of that month.
Use null when no date can be inferred.
"""


class AchievementDTO(BaseModel):
    name: str
    description: str
    type: Achievement.Type
    status: Achievement.Status
    tags: list[str]
    completion_date: date | None

    @model_validator(mode="after")
    def _normalize_completion(self) -> Self:
        # Reconcile status/completion_date to satisfy Achievement.clean() invariants.
        if self.status == Achievement.Status.COMPLETED and self.completion_date is None:
            self.status = Achievement.Status.IN_PROGRESS
        elif self.status != Achievement.Status.COMPLETED:
            self.completion_date = None
        return self


class CareerEventDTO(BaseModel):
    title: str
    organization: str
    type: CareerEvent.Type
    start_date: date | None
    end_date: date | None
    achievements: list[AchievementDTO]


class CVParseResultDTO(BaseModel):
    career_events: list[CareerEventDTO]
    unassigned_achievements: list[AchievementDTO]


class CVParserService:
    @staticmethod
    async def parse(file_bytes: bytes) -> CVParseResultDTO:
        encoded = base64.standard_b64encode(file_bytes).decode("utf-8")

        response = await get_async_client().messages.create(
            model=get_model(),
            max_tokens=4096,
            tools=[_CV_TOOL],
            tool_choice={"type": "tool", "name": "extract_cv"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": encoded,
                            },
                        },
                        {"type": "text", "text": _PROMPT},
                    ],
                }
            ],
        )

        return CVParseResultDTO.model_validate(response.content[0].input)
