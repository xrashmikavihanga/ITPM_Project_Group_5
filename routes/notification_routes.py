from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user
from routes.customer_routes import customer_required
from services.notification_service import for_user, mark_read
bp = Blueprint("notifications", __name__, url_prefix="/notifications")

@bp.app_context_processor
def unread():
    if not current_user.is_authenticated or current_user.role != "customer":
        return {}
    mine = for_user(current_user.id)
    return {"unread_count": mine.filter_by(is_read=False).count(), "latest_notifications": mine.limit(5).all()}

@bp.get("/")
@customer_required
def index():
    return render_template("customer/notifications.html",
                           rows=for_user(current_user.id).paginate(per_page=15, error_out=False))

@bp.post("/read-all", defaults={"item_id": None})
@bp.post("/<int:item_id>/read")
@customer_required
def read(item_id):
    mark_read(current_user.id, item_id)
    return redirect(url_for(".index"))
