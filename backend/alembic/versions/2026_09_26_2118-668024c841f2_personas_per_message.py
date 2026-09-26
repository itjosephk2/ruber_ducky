"""personas per message

Revision ID: 668024c841f2
Revises: 5640134fcfb9
Create Date: 2026-09-26 21:18:20.814724

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

import app.db  # autogenerate writes custom column types as app.db.UTCDateTime()


# revision identifiers, used by Alembic.
revision: str = '668024c841f2'
down_revision: Union[str, Sequence[str], None] = '5640134fcfb9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Move the persona from the conversation to each assistant message.

    Hand-edited: autogenerate dropped conversations.persona first, which would have lost
    the data before it could be copied. Order here is add, copy, constrain, then drop.
    """
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.add_column(sa.Column("persona", sa.String(length=50), nullable=True))
        batch_op.add_column(
            sa.Column(
                "routed_by",
                sa.Enum(
                    "mention", "model", "fallback", name="routedby", native_enum=False, length=20
                ),
                nullable=True,
            )
        )
        batch_op.add_column(sa.Column("route_reason", sa.String(length=200), nullable=True))

    # Existing replies came from their conversation's single persona.
    op.execute(
        """
        UPDATE messages
        SET persona = (SELECT persona FROM conversations WHERE conversations.id = messages.conversation_id),
            routed_by = 'fallback',
            route_reason = 'from before multi-persona conversations'
        WHERE role = 'assistant'
        """
    )

    # Autogenerate can't see new CHECK constraints on existing tables, so this is by hand.
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.create_check_constraint(
            "persona_matches_role", "(role = 'user') = (persona IS NULL)"
        )

    with op.batch_alter_table("conversations", schema=None) as batch_op:
        batch_op.drop_column("persona")


def downgrade() -> None:
    """Put a single persona back on each conversation: the last one that replied."""
    with op.batch_alter_table("conversations", schema=None) as batch_op:
        # A server default lets the NOT NULL column be added to existing rows.
        batch_op.add_column(
            sa.Column("persona", sa.String(length=50), nullable=False, server_default="professor")
        )

    op.execute(
        """
        UPDATE conversations
        SET persona = COALESCE(
            (SELECT persona FROM messages
             WHERE messages.conversation_id = conversations.id AND persona IS NOT NULL
             ORDER BY created_at DESC LIMIT 1),
            'professor'
        )
        """
    )

    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.drop_constraint("persona_matches_role", type_="check")
        batch_op.drop_column("route_reason")
        batch_op.drop_column("routed_by")
        batch_op.drop_column("persona")
