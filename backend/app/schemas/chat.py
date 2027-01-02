from pydantic import AliasChoices, BaseModel, Field, StringConstraints
from typing import Annotated


class ChatSessionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)


class ChatMessageCreate(BaseModel):
    role: str = Field(default="user", min_length=3, max_length=20)
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)] = Field(
        validation_alias=AliasChoices("content", "message"),
    )
