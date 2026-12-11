"""Initial database schema for Online Code Judge."""

from app import db


def upgrade():
    db.create_all()


def downgrade():
    db.drop_all()
