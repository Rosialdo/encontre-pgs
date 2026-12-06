"""Trigger que recusa UPDATE no log de auditoria [SEC-32].

DELETE continua permitido para a rotina de retenção (6 meses).
"""

from django.db import migrations

CRIAR = """
CREATE OR REPLACE FUNCTION auditoria_recusa_update() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'registro de auditoria é somente inserção (SEC-32)';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER auditoria_somente_insercao
BEFORE UPDATE ON auditoria_registroauditoria
FOR EACH ROW EXECUTE FUNCTION auditoria_recusa_update();
"""

REMOVER = """
DROP TRIGGER IF EXISTS auditoria_somente_insercao ON auditoria_registroauditoria;
DROP FUNCTION IF EXISTS auditoria_recusa_update();
"""


class Migration(migrations.Migration):
    dependencies = [("auditoria", "0001_initial")]

    operations = [migrations.RunSQL(CRIAR, REMOVER)]
