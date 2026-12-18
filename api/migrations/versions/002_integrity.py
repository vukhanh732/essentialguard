"""Enforce sandbox membership and prevent mutation of history."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("ALTER TABLE organisations ADD UNIQUE(id,sandbox_id)")
    op.execute("ALTER TABLE memberships ADD COLUMN sandbox_id varchar")
    op.execute(
        "UPDATE memberships m SET sandbox_id=o.sandbox_id FROM organisations o WHERE o.id=m.org_id"
    )
    op.execute("ALTER TABLE memberships ALTER COLUMN sandbox_id SET NOT NULL")
    op.execute(
        "ALTER TABLE memberships ADD FOREIGN KEY (org_id,sandbox_id) REFERENCES organisations(id,sandbox_id) ON DELETE CASCADE"
    )
    op.execute(
        "ALTER TABLE memberships ADD FOREIGN KEY (user_id,sandbox_id) REFERENCES users(id,sandbox_id) ON DELETE CASCADE"
    )
    op.execute("""CREATE FUNCTION guard_history() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF TG_OP='DELETE' AND pg_trigger_depth()>1 THEN RETURN OLD; END IF;
      RAISE EXCEPTION 'Immutable history';
    END; $$""")
    for table in ("audit", "evidence", "attempts", "verifications", "policies"):
        op.execute(
            f"CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION guard_history()"
        )


def downgrade():
    op.execute("DROP FUNCTION guard_history() CASCADE")
    op.execute("ALTER TABLE memberships DROP COLUMN sandbox_id")
    op.execute("ALTER TABLE organisations DROP CONSTRAINT organisations_id_sandbox_id_key")
