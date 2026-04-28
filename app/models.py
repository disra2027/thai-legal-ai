"""Data models for Thai Legal AI."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class LawSection(BaseModel):
    """One section (มาตรา) of a Thai law.

    This is the atomic unit of our knowledge base.
    Each section corresponds to one chunk in the vector store.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "law_id": "civil_commercial",
                "law_name": "ประมวลกฎหมายแพ่งและพาณิชย์",
                "section_num": 575,
                "section_label": "มาตรา 575",
                "book": "บรรพ 3",
                "title": "ลักษณะ 6",
                "chapter": "จ้างแรงงาน",
                "division": None,
                "heading": None,
                "text": "อันว่าจ้างแรงงานนั้น คือสัญญาซึ่งบุคคลคนหนึ่งเรียกว่าลูกจ้าง ตกลงจะทำงานให้แก่บุคคลอีกคนหนึ่งเรียกว่านายจ้าง...",
                "paragraphs": [
                    "อันว่าจ้างแรงงานนั้น คือสัญญาซึ่งบุคคลคนหนึ่งเรียกว่าลูกจ้าง ตกลงจะทำงานให้แก่บุคคลอีกคนหนึ่งเรียกว่านายจ้าง..."
                ],
                "source_url": "https://www.krisdika.go.th/...",
                "scraped_at": "2026-04-29",
                "last_amended": None,
            }
        }
    )

    # Identity
    law_id: Annotated[str, Field(description="Snake_case ID e.g. 'civil_commercial'")]
    law_name: Annotated[str, Field(description="Full Thai name of the law")]
    section_num: Annotated[int, Field(ge=1, description="Section number")]
    section_label: Annotated[str, Field(description="Display label e.g. 'มาตรา 575'")]

    # Hierarchy (optional, depends on law structure)
    book: str | None = Field(None, description="บรรพ (for ประมวล)")
    title: str | None = Field(None, description="ลักษณะ")
    chapter: str | None = Field(None, description="หมวด")
    division: str | None = Field(None, description="ส่วน")

    # Content
    heading: str | None = Field(None, description="Section heading if any")
    text: Annotated[str, Field(min_length=1, description="Full text of the section")]
    paragraphs: list[str] = Field(
        default_factory=list,
        description="Section split into วรรค (paragraphs)",
    )

    # Metadata
    source_url: Annotated[str, Field(description="URL where this was scraped from")]
    scraped_at: date
    last_amended: date | None = Field(None, description="Last amendment date if known")
