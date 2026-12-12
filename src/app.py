"""Flask web interface for managing warehouses."""

import math

from flask import Flask, abort, redirect, render_template, request, url_for

try:
    from .varasto import Varasto
except ImportError:
    from varasto import Varasto


app = Flask(__name__)
warehouses = []


def reset_warehouses():
    """Clear the in-memory warehouses (used by tests)."""
    warehouses.clear()


def _quantity(field):
    """Return a non-negative finite quantity from a form field."""
    try:
        quantity = float(request.form[field])
    except (KeyError, ValueError):
        return None

    if not math.isfinite(quantity) or quantity < 0:
        return None

    return quantity


def _error_response(message):
    """Render the warehouse page with a validation error."""
    return render_template(
        "index.html",
        warehouses=warehouses,
        error=message,
    ), 400


def _create_warehouse(legacy=False):
    """Create a warehouse from a submitted name and capacity."""
    name = request.form.get("name", "").strip()
    capacity = _quantity("capacity")
    invalid_capacity = capacity is None or (legacy and capacity == 0)
    if not name or invalid_capacity:
        if legacy:
            return redirect(url_for("index"))
        return _error_response(
            "Please provide a name and a valid capacity for the warehouse."
        )

    stock = Varasto(capacity)
    warehouses.append({"name": name, "stock": stock, "warehouse": stock})
    return redirect(url_for("index"))


def _warehouse_stock(warehouse_id, action, legacy=False):
    """Return a warehouse stock for a valid warehouse and action."""
    if action not in ("add", "remove"):
        abort(404)
    if legacy:
        warehouse_id -= 1
    if warehouse_id < 0 or warehouse_id >= len(warehouses):
        abort(404)

    return warehouses[warehouse_id]["stock"]


def _update_warehouse(warehouse_id, action, legacy=False):
    """Update stock using the selected web interface form convention."""
    stock = _warehouse_stock(warehouse_id, action, legacy)
    field = "amount" if legacy else "quantity"
    quantity = _quantity(field)
    if quantity is None:
        if legacy:
            return redirect(url_for("index"))
        return _error_response(
            "Please enter a valid quantity greater than or equal to zero."
        )
    if action == "add":
        stock.lisaa_varastoon(quantity)
    else:
        stock.ota_varastosta(quantity)

    return redirect(url_for("index"))


@app.get("/")
def index():
    """List warehouses and provide forms for managing them."""
    return render_template("index.html", warehouses=warehouses)


@app.post("/warehouses")
def create_warehouse():
    """Create a warehouse with the submitted name and capacity."""
    return _create_warehouse()


@app.post("/create")
def create_warehouse_legacy():
    """Create a warehouse using the original web interface route."""
    return _create_warehouse(legacy=True)


@app.post("/warehouses/<int:warehouse_id>/<action>")
def update_warehouse(warehouse_id, action):
    """Add stock to or remove stock from a warehouse."""
    legacy = "amount" in request.form and "quantity" not in request.form
    return _update_warehouse(warehouse_id, action, legacy)


if __name__ == "__main__":
    app.run()
