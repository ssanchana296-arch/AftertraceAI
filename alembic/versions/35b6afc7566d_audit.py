from alembic import op
revision='35b6afc7566d'
down_revision='34b6afc7566c'
branch_labels=None
depends_on=None
def upgrade():
    if op.get_bind().dialect.name=='sqlite':
        for action in ('UPDATE','DELETE'):
            op.execute(f"CREATE TRIGGER audit_no_{action.lower()} BEFORE {action} ON audit_logs BEGIN SELECT RAISE(ABORT, 'Immutable audit'); END")
    else:
        op.execute("CREATE FUNCTION protect_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Immutable audit'; END; $$")
        op.execute('CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON audit_logs FOR EACH ROW EXECUTE FUNCTION protect_audit()')
def downgrade():
    if op.get_bind().dialect.name=='sqlite':
        for action in ('update','delete'): op.execute('DROP TRIGGER audit_no_'+action)
    else:
        op.execute('DROP TRIGGER audit_immutable ON audit_logs'); op.execute('DROP FUNCTION protect_audit()')
