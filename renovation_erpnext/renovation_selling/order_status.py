import frappe
from six import string_types

@frappe.whitelist()
def get_order_status(doctype, name, send_full_doc=False):
    """ Get the Order Status and related details

    !!! send_full_doc !!! TODO
    havent decided yet on this and how things would go around

    A single sale could start from Quotation, Sales Order or from anywhere
    This function could start from any point and get the rest of related docs
    Necessity of this function is when Sales Order turns Completed when an UNPAID Sales Invoice and Delivery Note is made

    Args:
        doctype (str)          : Reference Doctype to start sales flow from
        name (str)             : Reference Name
        send_full_doc (bool)   : Send the whole doc instead of status
    Returns:
        {
            summary_status: Completed | Closed | To Bill | To Pay | To Delivery and combinations
            quotations: {
                QTN-00001: Completed
            }
            sales_orders: {
                SO-00001: Completed
                SO-00002: Completed
            }
            sales_invoices: {
                SINV-00001: Completed
            }
            payment_entries: {
                PE-000001: Completed
            }
        }
    """
    if frappe.db.get_value(doctype, name, "docstatus") != 1:
        frappe.throw("Referencing DocType is not submitted")
    response = frappe._dict({
        "ref_dt": doctype,
        "ref_dn": name,
        "per_delivered": 0,
        "per_billed": 0,
        "outstanding_amount": 0
    })
    
    # initialize related_dn with reference dt and start from there
    related_dt = { }

    def add_to_related_dt(dt, dn):
        related_dt.setdefault(dt, set()).add(dn)
    
    def is_doc_loaded(dt, dn):
        return related_dt.get(dt) and dn in related_dt[dt]

    def loadQuotation(qtn):
        if not qtn or is_doc_loaded("Quotation", qtn):
            return
        add_to_related_dt("Quotation", qtn)
        qtnObj = response.setdefault("quotations", {})
        qtnObj[qtn] = frappe.get_doc("Quotation", qtn).as_dict()

        # fetch related sales orders of this
        sos = [
            x.parent for x in frappe.db.sql("""
                SELECT parent FROM `tabSales Order Item` soi
                WHERE prevdoc_docname=%(qtn)s
                AND (SELECT docstatus FROM `tabSales Order` WHERE name=soi.parent)=1
                """, {"qtn": qtn}, as_dict=1)
        ]

        for so in sos:
            loadSalesOrder(so)
    
    def loadSalesOrder(so):
        if not so or is_doc_loaded("Sales Order", so):
            return

        add_to_related_dt("Sales Order", so)
        soObj = response.setdefault("sales_orders", {})
        soObj[so] = frappe.get_doc("Sales Order", so).as_dict()

        # per_delivered && per_billed can be found here
        # TODO: When multiple sales orders are involved, we may have to do it a bit differently
        so_doc = soObj[so]
        response.per_delivered = so_doc.per_delivered
        response.per_billed = so_doc.per_billed
        
        # get Quotations
        qtns = [x.prevdoc_docname for x in frappe.db.sql("""
            SELECT prevdoc_docname FROM `tabSales Order Item`
            WHERE parent=%(so)s
        """, {"so": so}, as_dict=1)]
        for qtn in qtns:
            loadQuotation(qtn)
        
        # get related Sales Invoice, Payment Entry, Delviery Note
        invs = [x.parent for x in frappe.db.sql("""
            SELECT parent from `tabSales Invoice Item` sii
            WHERE sales_order=%(so)s
            AND (SELECT docstatus FROM `tabSales Invoice` WHERE name=sii.parent)=1
        """, {"so": so}, as_dict=1)]

        for inv in invs:
            loadInvoices(inv)
        
        delivery_notes = [x.parent for x in frappe.db.sql("""
            SELECT parent from `tabDelivery Note Item` dni
            WHERE against_sales_order=%(so)s
            AND (SELECT docstatus FROM `tabDelivery Note` WHERE name=dni.parent)=1
        """, {"so": so}, as_dict=1)]

        for delivery_note in delivery_notes:
            loadDeliveryNote(delivery_note)
    
    def loadInvoices(inv):
        if not inv or is_doc_loaded("Sales Invoice", inv):
            return
        add_to_related_dt("Sales Invoice", inv)
        inv_doc = frappe.get_doc("Sales Invoice", inv).as_dict()
        response.setdefault("sales_invoices", {})[inv] = inv_doc

        # outstanding_amount
        response.outstanding_amount = inv_doc.outstanding_amount

        # load delivery notes
        delivery_notes = [x.parent for x in frappe.db.sql("""
            SELECT parent from `tabDelivery Note Item` dni
            WHERE against_sales_invoice=%(sinv)s
            AND (SELECT docstatus FROM `tabDelivery Note` WHERE name=dni.parent)=1
        """, {"sinv": inv}, as_dict=1)]

        for delivery_note in delivery_notes:
            loadDeliveryNote(delivery_note)
        
        # load Sales Order
        sos = [x.sales_order for x in frappe.db.sql("""
            SELECT sales_order FROM `tabSales Invoice Item`
            WHERE parent=%(sinv)s
        """, {"sinv": inv}, as_dict=1)]

        for so in sos:
            loadSalesOrder(so)
    
    def loadDeliveryNote(dn):
        pass
    
    def loadPaymentEntry(dn):
        pass

    # based on current doctype, lets call specific func
    if doctype == "Quotation":
        fn = loadQuotation
    elif doctype == "Sales Order":
        fn = loadSalesOrder
    elif doctype == "Sales Invoice":
        fn = loadInvoices
    elif doctype == "Delivery Note":
        fn = loadDeliveryNote
    elif doctype == "Payment Entry":
        fn = loadPaymentEntry

    fn(name)

    if "sales_orders" not in response and "sales_invoices" in response:
        response.per_billed = 100
    
    if "sales_invoices" not in response and "sales_orders" in response:
        so = response.sales_orders.values()[0]
        response.outstanding_amount = so.grand_total - (so.advance_paid or 0)

    status_arr = []
    if response.per_delivered < 100:
        status_arr.append("Deliver")
    
    if response.per_billed < 100:
        status_arr.append("Bill")
    elif response.outstanding_amount > 0:
        status_arr.append("Pay")
    
    if len(status_arr) > 0:
        response.status = "To " + (", ".join(status_arr[:-1]) + " and " + status_arr[-1] if len(status_arr) > 1 else status_arr[0])
    else:
        response.status = "Completed"

    return response

@frappe.whitelist()
def get_customer_orders(customer, doctype=None, send_full_doc=False):
    """Gets all the orders made by this customer
    This is useful to show Order History

    Args:
        customer (str)  : Whose orders to show
        doctype (str)   : What doctype to check
                        If not specified, it will goto Sales Order & Sales Invoice and return a grouped result
    """
    if not isinstance(customer, string_types): return []
    res = []
    if doctype:
        for f in frappe.get_list(doctype, {"customer": customer, "docstatus": 1}):
            res.append(get_order_status(doctype, f.name, send_full_doc))
    else:
        frappe.throw("Not implemented")
    
    return res