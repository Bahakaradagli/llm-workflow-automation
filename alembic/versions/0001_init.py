"""init schema

Revision ID: 0001
Revises:
Create Date: 2024-01-01
"""
from alembic import op
import sqlalchemy as sa

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('workflows',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(150), nullable=False, unique=True),
        sa.Column('description', sa.Text()),
        sa.Column('trigger_description', sa.Text(), nullable=False),
        sa.Column('steps', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(20), default='ACTIVE'),
        sa.Column('created_by', sa.String(150)),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table('workflow_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('workflow_id', sa.Integer(), sa.ForeignKey('workflows.id'), nullable=False),
        sa.Column('status', sa.String(20), default='RUNNING'),
        sa.Column('input_data', sa.JSON()),
        sa.Column('final_output', sa.Text()),
        sa.Column('error_message', sa.Text()),
        sa.Column('total_tokens', sa.Integer()),
        sa.Column('duration_ms', sa.Integer()),
        sa.Column('triggered_by', sa.String(150)),
        sa.Column('started_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('finished_at', sa.DateTime()),
    )
    op.create_index('ix_workflow_runs_workflow_id', 'workflow_runs', ['workflow_id'])

    op.create_table('step_results',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('run_id', sa.Integer(), sa.ForeignKey('workflow_runs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_index', sa.Integer(), nullable=False),
        sa.Column('step_name', sa.String(150)),
        sa.Column('tool_name', sa.String(100)),
        sa.Column('status', sa.String(20), default='PENDING'),
        sa.Column('input_context', sa.Text()),
        sa.Column('llm_output', sa.Text()),
        sa.Column('tool_output', sa.Text()),
        sa.Column('prompt_tokens', sa.Integer()),
        sa.Column('completion_tokens', sa.Integer()),
        sa.Column('duration_ms', sa.Integer()),
        sa.Column('error', sa.Text()),
        sa.Column('executed_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('ix_step_results_run_id', 'step_results', ['run_id'])


def downgrade():
    op.drop_table('step_results')
    op.drop_table('workflow_runs')
    op.drop_table('workflows')
