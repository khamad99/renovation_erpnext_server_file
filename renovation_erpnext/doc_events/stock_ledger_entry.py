import frappe
from frappe.realtime import get_user_room, get_site_room

def on_submit(doc, method):
  on_stock_update(doc.item_code, doc.actual_qty, doc.warehouse, doc.company, 1)

def on_cancel(doc, method):
  on_stock_update(doc.item_code, doc.actual_qty, doc.warehouse, doc.company, -1)


def on_stock_update(item, qty, warehouse, company, multiplier, user=None):
  event = "stock_update"
  qty = (qty or 0) * multiplier
  socketio_data = frappe._dict({
		"item": item,
		"item_group": frappe.db.get_value("Item", item, "item_group"),
    "qty": abs(qty)
	})

  if user:
    room = get_user_room(user)
  else:
    room = get_site_room()

  existing = [
    e for e in frappe.local.realtime_log
    # e = [event, message, room]
    if (e[0] == event and e[1].item == item and e[2] == room)
  ]
  if len(existing) > 0:
    socketio_data = existing[0][1]

  if qty > 0:
    socketio_data.to_warehouse = warehouse
  elif qty < 0:
    socketio_data.from_warehouse = warehouse
  else:
    socketio_data.warehouse = warehouse

  if len(existing) == 0:
    if user:
      frappe.publish_realtime(event, socketio_data, after_commit=True, user=user)
    else:
      frappe.publish_realtime(event, socketio_data, after_commit=True)
  