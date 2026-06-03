"""add_form_status_columns_and_shift_duties_table

Revision ID: a1f2e3d4b5c6
Revises: 549b50f29ba5
Create Date: 2026-05-21 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1f2e3d4b5c6'
down_revision: Union[str, None] = '549b50f29ba5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # form_status on assignment_submissions
    op.add_column(
        'assignment_submissions',
        sa.Column('form_status', sa.String(30), nullable=False, server_default='SUBMITTED'),
    )

    # form_status on documents
    op.add_column(
        'documents',
        sa.Column('form_status', sa.String(30), nullable=False, server_default='SUBMITTED'),
    )

    # form_status on attendance_correction_requests
    op.add_column(
        'attendance_correction_requests',
        sa.Column('form_status', sa.String(30), nullable=False, server_default='SUBMITTED'),
    )

    # shift_duties table
    op.create_table(
        'shift_duties',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('store_id', sa.String(36), nullable=True),
        sa.Column('assigned_by_id', sa.String(36), nullable=False),
        sa.Column('assigned_by_name', sa.String(255), nullable=False),
        sa.Column('assigned_to_id', sa.String(36), nullable=False),
        sa.Column('assigned_to_name', sa.String(255), nullable=False),
        sa.Column('shift_date', sa.String(10), nullable=False),
        sa.Column('shift_start', sa.String(5), nullable=False),
        sa.Column('shift_end', sa.String(5), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(30), nullable=False, server_default='assigned'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

    # deep_link on notifications (if not already present)
    try:
        op.add_column(
            'notifications',
            sa.Column('deep_link', sa.String(255), nullable=True),
        )
    except Exception:
        pass  # Column may already exist


def downgrade() -> None:
    op.drop_table('shift_duties')
    op.drop_column('attendance_correction_requests', 'form_status')
    op.drop_column('documents', 'form_status')
    op.drop_column('assignment_submissions', 'form_status')
    try:
        op.drop_column('notifications', 'deep_link')
    except Exception:
        pass
