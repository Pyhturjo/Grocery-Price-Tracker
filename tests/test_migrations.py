from alembic import command
from alembic.config import Config


def test_migrations_match_the_models():
    command.check(Config("alembic.ini"))
