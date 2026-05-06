import base64
from dataclasses import dataclass, field, fields

from apps.ai.client import get_async_client, get_model

_ACHIEVEMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "description": {"type": "string"},
        "type": {
            "type": "string",
            "enum": ["skill", "project", "cert", "event", "milestone", "other"],
        },
        "status": {
            "type": "string",
            "enum": ["draft", "in_progress", "completed"],
        },
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Relevant skill or technology tags.",
        },
        "completion_date": {
            "type": "string",
            "description": "ISO date YYYY-MM-DD. Only when status is completed.",
        },
    },
    "required": ["name", "type", "status"],
}

_CV_TOOL = {
    "name": "extract_cv",
    "description": "Extract career events and achievements from a CV or resume.",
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
                            "enum": [
                                "job",
                                "education",
                                "freelance",
                                "volunteer",
                                "other",
                            ],
                        },
                        "start_date": {
                            "type": "string",
                            "description": "ISO date YYYY-MM-DD or YYYY-MM.",
                        },
                        "end_date": {
                            "type": "string",
                            "description": "ISO date YYYY-MM-DD or YYYY-MM. Omit if current role.",
                        },
                        "achievements": {
                            "type": "array",
                            "items": _ACHIEVEMENT_SCHEMA,
                            "description": "Achievements and accomplishments from this specific role or period.",
                        },
                    },
                    "required": ["title", "type", "start_date", "achievements"],
                },
            },
            "unassigned_achievements": {
                "type": "array",
                "items": _ACHIEVEMENT_SCHEMA,
                "description": "Achievements that cannot be attributed to any specific career event (e.g. standalone certifications, personal projects).",
            },
        },
        "required": ["career_events", "unassigned_achievements"],
    },
}

_PROMPT = """
Extract all career events (jobs, education, freelance, etc.) and notable achievements
from this CV. For achievements, be specific: pull out concrete accomplishments, projects,
certifications, skills demonstrated, and milestones. Infer type and status from context.
Nest each achievement under the career event it belongs to. Only use unassigned_achievements
for items that cannot be linked to any specific career event.
"""


@dataclass
class AchievementDTO:
    name: str
    type: str
    status: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    completion_date: str | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "AchievementDTO":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class CareerEventDTO:
    title: str
    type: str
    start_date: str
    organization: str = ""
    end_date: str | None = None
    achievements: list[AchievementDTO] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "CareerEventDTO":
        known = {f.name for f in fields(cls)} - {"achievements"}
        return cls(
            **{k: v for k, v in data.items() if k in known},
            achievements=[
                AchievementDTO.from_dict(a) for a in data.get("achievements", [])
            ],
        )


@dataclass
class CVParseResultDTO:
    career_events: list[CareerEventDTO]
    unassigned_achievements: list[AchievementDTO]

    @classmethod
    def from_dict(cls, data: dict) -> "CVParseResultDTO":
        return cls(
            career_events=[
                CareerEventDTO.from_dict(e) for e in data.get("career_events", [])
            ],
            unassigned_achievements=[
                AchievementDTO.from_dict(a)
                for a in data.get("unassigned_achievements", [])
            ],
        )


class CVParserService:
    async def parse(self, file_bytes: bytes) -> CVParseResultDTO:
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

        return CVParseResultDTO.from_dict(response.content[0].input)
