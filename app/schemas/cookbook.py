from pydantic import BaseModel


class CookbookResponse(BaseModel):
    run_id: str
    markdown: str
