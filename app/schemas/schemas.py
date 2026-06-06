from datetime import datetime
from pydantic import BaseModel, Field
from app.models.models import WorkflowStatus, RunStatus, StepStatus


class StepDefinition(BaseModel):
    name: str
    tool: str   # summarize | classify | extract | notify | route
    description: str
    prompt_template: str


class WorkflowCreate(BaseModel):
    name: str = Field(max_length=150)
    description: str | None = None
    trigger_description: str
    steps: list[StepDefinition]
    created_by: str | None = None


class WorkflowResponse(BaseModel):
    id: int
    name: str
    description: str | None
    trigger_description: str
    steps: list[dict]
    status: WorkflowStatus
    created_by: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TriggerRequest(BaseModel):
    input_data: dict = Field(description="Input payload for the workflow (e.g. email body, document text)")
    triggered_by: str | None = None


class StepResultResponse(BaseModel):
    id: int
    step_index: int
    step_name: str
    tool_name: str | None
    status: StepStatus
    input_context: str | None
    llm_output: str | None
    tool_output: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    duration_ms: int | None
    error: str | None
    executed_at: datetime

    model_config = {"from_attributes": True}


class WorkflowRunResponse(BaseModel):
    id: int
    workflow_id: int
    status: RunStatus
    input_data: dict | None
    final_output: str | None
    error_message: str | None
    total_tokens: int | None
    duration_ms: int | None
    triggered_by: str | None
    started_at: datetime
    finished_at: datetime | None
    step_results: list[StepResultResponse]

    model_config = {"from_attributes": True}
