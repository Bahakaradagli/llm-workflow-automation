import time
import json
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from openai import AsyncOpenAI
from app.core.config import settings
from app.models.models import Workflow, WorkflowRun, StepResult, RunStatus, StepStatus
from app.services.tools import execute_tool
import logging

logger = logging.getLogger(__name__)

_client: AsyncOpenAI | None = None


def get_llm() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
    return _client


class WorkflowEngine:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def trigger(self, workflow: Workflow, input_data: dict, triggered_by: str | None) -> WorkflowRun:
        run = WorkflowRun(
            workflow_id=workflow.id,
            status=RunStatus.RUNNING,
            input_data=input_data,
            triggered_by=triggered_by,
        )
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)

        total_start = time.time()
        total_tokens = 0
        context = dict(input_data)  # mutable execution context passed between steps

        try:
            for idx, step_def in enumerate(workflow.steps):
                step_start = time.time()
                step_result = StepResult(
                    run_id=run.id,
                    step_index=idx,
                    step_name=step_def["name"],
                    tool_name=step_def.get("tool"),
                    status=StepStatus.RUNNING,
                    input_context=json.dumps(context, ensure_ascii=False)[:2000],
                )
                self.db.add(step_result)
                await self.db.commit()
                await self.db.refresh(step_result)

                try:
                    # Build prompt from template + context
                    prompt = step_def["prompt_template"].format(**context)

                    # Call LLM
                    llm_response = await get_llm().chat.completions.create(
                        model=settings.chat_model,
                        messages=[
                            {"role": "system", "content": f"You are an enterprise workflow assistant executing step: {step_def['description']}"},
                            {"role": "user", "content": prompt},
                        ],
                        temperature=0.1,
                    )
                    llm_output = llm_response.choices[0].message.content
                    p_tokens = llm_response.usage.prompt_tokens if llm_response.usage else 0
                    c_tokens = llm_response.usage.completion_tokens if llm_response.usage else 0
                    total_tokens += (p_tokens or 0) + (c_tokens or 0)

                    # Execute tool
                    tool_output = await execute_tool(step_def.get("tool", "summarize"), llm_output, context)

                    # Propagate outputs to context for next steps
                    context[f"step_{idx}_output"] = tool_output
                    context[f"step_{idx}_llm"] = llm_output

                    step_result.status = StepStatus.COMPLETED
                    step_result.llm_output = llm_output
                    step_result.tool_output = tool_output
                    step_result.prompt_tokens = p_tokens
                    step_result.completion_tokens = c_tokens
                    step_result.duration_ms = int((time.time() - step_start) * 1000)
                    await self.db.commit()
                    logger.info("Step %d [%s] completed", idx, step_def["name"])

                except Exception as e:
                    step_result.status = StepStatus.FAILED
                    step_result.error = str(e)
                    step_result.duration_ms = int((time.time() - step_start) * 1000)
                    await self.db.commit()
                    raise RuntimeError(f"Step {idx} ({step_def['name']}) failed: {e}") from e

            # Workflow completed
            last_output = context.get(f"step_{len(workflow.steps)-1}_output", "Workflow completed.")
            run.status = RunStatus.COMPLETED
            run.final_output = last_output
            run.total_tokens = total_tokens
            run.duration_ms = int((time.time() - total_start) * 1000)
            run.finished_at = datetime.utcnow()
            await self.db.commit()
            logger.info("Workflow run %d completed in %dms", run.id, run.duration_ms)

        except Exception as e:
            run.status = RunStatus.FAILED
            run.error_message = str(e)
            run.duration_ms = int((time.time() - total_start) * 1000)
            run.finished_at = datetime.utcnow()
            await self.db.commit()
            logger.error("Workflow run %d failed: %s", run.id, e)

        await self.db.refresh(run)
        return run
