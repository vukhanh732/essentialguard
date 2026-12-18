"""Initial isolated evidence workbench schema."""

from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE sandboxes (
	id VARCHAR NOT NULL,
	token_hash VARCHAR NOT NULL,
	csrf VARCHAR NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	active_org VARCHAR NOT NULL,
	actor VARCHAR NOT NULL,
	role VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (token_hash)
)""")
    op.execute("""CREATE TABLE organisations (
	id VARCHAR NOT NULL,
	sandbox_id VARCHAR NOT NULL,
	name VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (sandbox_id, name),
	FOREIGN KEY(sandbox_id) REFERENCES sandboxes (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_organisations_sandbox_id ON organisations (sandbox_id)""")
    op.execute("""CREATE TABLE users (
	id VARCHAR NOT NULL,
	sandbox_id VARCHAR NOT NULL,
	name VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (id, sandbox_id),
	FOREIGN KEY(sandbox_id) REFERENCES sandboxes (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE memberships (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	user_id VARCHAR NOT NULL,
	role VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (org_id, user_id),
	FOREIGN KEY(org_id) REFERENCES organisations (id) ON DELETE CASCADE,
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE devices (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	asset_id VARCHAR NOT NULL,
	owner VARCHAR NOT NULL,
	windows VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (id, org_id),
	UNIQUE (org_id, asset_id),
	FOREIGN KEY(org_id) REFERENCES organisations (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_devices_org_id ON devices (org_id)""")
    op.execute("""CREATE TABLE policies (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	reference VARCHAR NOT NULL,
	product_id VARCHAR NOT NULL,
	minimum VARCHAR NOT NULL,
	rule_version VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (id, org_id),
	FOREIGN KEY(org_id) REFERENCES organisations (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE evidence (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	device_id VARCHAR NOT NULL,
	snapshot JSON NOT NULL,
	digest VARCHAR NOT NULL,
	received_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (id, org_id),
	UNIQUE (org_id, digest),
	FOREIGN KEY(device_id, org_id) REFERENCES devices (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(org_id) REFERENCES organisations (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_evidence_org_id ON evidence (org_id)""")
    op.execute("""CREATE TABLE findings (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	code VARCHAR NOT NULL,
	device_id VARCHAR NOT NULL,
	policy_id VARCHAR NOT NULL,
	before_id VARCHAR NOT NULL,
	title VARCHAR NOT NULL,
	kind VARCHAR NOT NULL,
	priority VARCHAR NOT NULL,
	owner VARCHAR,
	due DATE,
	status VARCHAR NOT NULL,
	fixed_at TIMESTAMP WITH TIME ZONE,
	last_collection TIMESTAMP WITH TIME ZONE,
	observation VARCHAR NOT NULL,
	version INTEGER NOT NULL,
	parent_id VARCHAR,
	PRIMARY KEY (id),
	UNIQUE (id, org_id),
	UNIQUE (org_id, code),
	FOREIGN KEY(device_id, org_id) REFERENCES devices (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(policy_id, org_id) REFERENCES policies (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(before_id, org_id) REFERENCES evidence (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(parent_id, org_id) REFERENCES findings (id, org_id),
	FOREIGN KEY(org_id) REFERENCES organisations (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_findings_org_id ON findings (org_id)""")
    op.execute("""CREATE TABLE attempts (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	finding_id VARCHAR NOT NULL,
	actor VARCHAR NOT NULL,
	note VARCHAR NOT NULL,
	at TIMESTAMP WITH TIME ZONE NOT NULL,
	review JSON,
	PRIMARY KEY (id),
	FOREIGN KEY(finding_id, org_id) REFERENCES findings (id, org_id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE verifications (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	finding_id VARCHAR NOT NULL,
	evidence_id VARCHAR,
	at TIMESTAMP WITH TIME ZONE NOT NULL,
	actor VARCHAR NOT NULL,
	result JSON NOT NULL,
	policy_reference VARCHAR NOT NULL,
	rule_version VARCHAR NOT NULL,
	minimum VARCHAR NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(finding_id, org_id) REFERENCES findings (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(evidence_id, org_id) REFERENCES evidence (id, org_id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE audit (
	id VARCHAR NOT NULL,
	org_id VARCHAR NOT NULL,
	finding_id VARCHAR,
	actor VARCHAR NOT NULL,
	action VARCHAR NOT NULL,
	at TIMESTAMP WITH TIME ZONE NOT NULL,
	details VARCHAR NOT NULL,
	evidence_id VARCHAR,
	PRIMARY KEY (id),
	FOREIGN KEY(finding_id, org_id) REFERENCES findings (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(evidence_id, org_id) REFERENCES evidence (id, org_id) ON DELETE CASCADE,
	FOREIGN KEY(org_id) REFERENCES organisations (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_audit_org_id ON audit (org_id)""")


def downgrade():
    op.drop_table("verifications")
    op.drop_table("audit")
    op.drop_table("attempts")
    op.drop_table("findings")
    op.drop_table("evidence")
    op.drop_table("policies")
    op.drop_table("memberships")
    op.drop_table("devices")
    op.drop_table("users")
    op.drop_table("organisations")
    op.drop_table("sandboxes")
