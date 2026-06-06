from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import Workflow, WorkflowRun, WorkflowStatus
from app.schemas.schemas import WorkflowCreate, WorkflowResponse, TriggerRequest, WorkflowRunResponse
from app.services.workflow_engine import WorkflowEngine

router = APIRouter(prefix="/api/v1/workflows", tags=["Workflows"])


@router.get("", response_model=list[WorkflowResponse])
async def list_workflows(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workflow).where(Workflow.status == WorkflowStatus.ACTIVE))
    return result.scalars().all()


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    wf = await db.get(Workflow, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return wf


@router.post("", response_model=WorkflowResponse, status_code=201)
async def create_workflow(payload: WorkflowCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workflow).where(Workflow.name == payload.name))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Workflow name already exists: {payload.name}")

    wf = Workflow(
        name=payload.name,
        description=payload.description,
        trigger_description=payload.trigger_description,
        steps=[s.model_dump() for s in payload.steps],
        created_by=payload.created_by,
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    return wf


@router.post("/{workflow_id}/trigger", response_model=WorkflowRunResponse)
async def trigger_workflow(workflow_id: int, request: TriggerRequest, db: AsyncSession = Depends(get_db)):
    """Trigger a workflow run with input data. Executes all steps synchronously."""
    wf = await db.get(Workflow, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if wf.status != WorkflowStatus.ACTIVE:
        raise HTTPException(status_code=422, detail="Workflow is not active")

    run = await WorkflowEngine(db).trigger(wf, request.input_data, request.triggered_by)

    # Reload with step results
    result = await db.execute(
        select(WorkflowRun).where(WorkflowRun.id == run.id)
    )
    loaded_run = result.scalar_one()
    await db.refresh(loaded_run)
    return loaded_run


@router.get("/{workflow_id}/runs", response_model=list[WorkflowRunResponse])
async def get_runs(workflow_id: int, limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WorkflowRun)
        .where(WorkflowRun.workflow_id == workflow_id)
        .order_by(WorkflowRun.started_at.desc())
        .limit(limit)
    )
    return result.scalars().all()


@router.delete("/{workflow_id}", status_code=204)
async def deactivate_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    wf = await db.get(Workflow, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    wf.status = WorkflowStatus.INACTIVE
    await db.commit()
