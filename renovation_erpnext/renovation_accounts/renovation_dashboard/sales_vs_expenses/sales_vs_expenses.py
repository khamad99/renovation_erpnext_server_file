from __future__ import unicode_literals

import frappe
from frappe.utils import get_first_day, today, DATE_FORMAT


def get_context(**kwargs):

    params = frappe._dict(kwargs.get("params", {}))

    if not params.get("from_date"):
        params.from_date = get_first_day(today()).strftime(DATE_FORMAT)

    if not params.get("to_date"):
        params.to_date = today()

    return {
        "data": [
            {
                "label": "Sales",
                "value": get_total("Sales Invoice", "base_grand_total", "posting_date", params)
            },
            {
                "label": "Expenses",
                "value": get_total("Expense Entry", "base_total_expense", "posting_date", params)
            }
        ]
    }


def get_total(dt, sum_field, date_field, params):
    return frappe.db.sql("""
   SELECT sum({field})
   FROM `tab{dt}`
   WHERE
    docstatus=1
    AND {date_field} >= '{from_date}'
    AND {date_field} <= '{to_date}'
  """
                         .format(field=sum_field, dt=dt, date_field=date_field, from_date=params.from_date, to_date=params.to_date), debug=1)[0][0] or 0
