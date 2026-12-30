from datetime import datetime
from extensions import db
C, FK = db.Column, db.ForeignKey
S, I, D = db.String, db.Integer, db.DateTime
def ref(table, **kw):
    return C(I, FK(f"{table}.id", ondelete="RESTRICT"), index=True, **{"nullable": False, **kw})
def rel(target, name, **kw):
    # No delete cascades: history is protected by ON DELETE RESTRICT.
    return db.relationship(target, backref=db.backref(name, passive_deletes="all"), **kw)
class Base(db.Model):
    __abstract__ = True
    id = C(I, primary_key=True)
    created_at = C(D, default=datetime.utcnow, nullable=False)
    updated_at = C(D, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
