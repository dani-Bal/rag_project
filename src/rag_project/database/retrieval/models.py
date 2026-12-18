from pydantic import BaseModel, Field


class RetrievedDocumentChunk(BaseModel):
    # title: str = Field(description="Title of the doc")
    id: int = Field(description="The id ientifying the chunk uniquely.")
    text: str = Field(description="Text contained in the chunk")
