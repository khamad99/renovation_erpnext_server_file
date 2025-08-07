import frappe
from frappe.utils import today, add_days, add_months, add_years, getdate

@frappe.whitelist()
def is_valid(party_type, party, item, date=None):
    if date:
        date = getdate(date)
    else:
        date = today()
    have = frappe.db.sql("""select count(*) from `tabRenovation Contract Item`
    where party_type=%(party_type)s and party=%(party)s and `tabRenovation Contract`.docstatus = 1 and item_code=%(item)s
    and date(expiry_date) >= date(%(d)s) and date(start_date) <= date(%(d)s)""",
    {
		"party_type": party_type,
		"party": party,
		"d": date,
		"item": item
	})[0][0]
    if have:
        return True
    return False


@frappe.whitelist()
def has_balance(party_type, party, item, date=None):
    if date:
        date = getdate(date)
    else:
        date = today()
    have = frappe.db.sql("""select sum(qty) as abl_qty from `tabRenovation Contract Consumable Entry`
    where party_type=%(party_type)s and party=%(party)s and docstatus = 1 and item_code=%(item)s 
    and date(expiry_date) >= date(%(d)s) and date(start_date) <= date(%(d)s)""",
	{
		"party_type": party_type,
		"party": party,
		"d": date,
		"item": item
	})[0][0]
    if have and have > 0:
        return True
    return False

@frappe.whitelist()
def get_balance(party_type, party, item=None, date=None):
	if date:
		date = getdate(date)
	else:
		date = today()
	
	param_dict = {
		"party_type": party_type,
		"party": party,
		"d": date,
		"item": item
	}

    # IMPORTANT
    # We have to group by contract, item_code to get qty fine since its like a ledger
    # This is done on the second part of the UNION
	
	return frappe.db.sql("""
    select
        cntr.name as contract, cntr_item.item_code, cntr_item.qty, cntr_item.expiry_date, cntr_item.contract_type
    from `tabRenovation Contract` cntr JOIN `tabRenovation Contract Item` cntr_item
    ON cntr.name = cntr_item.parent
    where party_type=%(party_type)s and party=%(party)s and cntr.docstatus = 1
    and cntr_item.contract_type != 'Consumable Contract' AND cntr_item.item_code IS NOT NULL
    AND (
        CASE
            WHEN cntr_item.expiry_date IS NOT NULL
            THEN date(cntr_item.expiry_date) >= date(%(d)s)
            ELSE TRUE
        END
    ) {item_condition}
    
    UNION

    select
        contract, item_code, SUM(qty) as qty, expiry_date, 'Consumable Contract' AS contract_type
    from `tabRenovation Contract Consumable Entry`
    where party_type=%(party_type)s and party=%(party)s and docstatus = 1 {item_condition}
	AND (
		CASE
			WHEN expiry_date IS NOT NULL
			THEN date(expiry_date) >= date(%(d)s)
			ELSE TRUE
		END
	)
    AND item_code IS NOT NULL
    and date(start_date) <= date(%(d)s) GROUP BY contract, item_code""".format(
        item_condition="and item_code = %(item)s" if item else ""
    ),
	param_dict, as_dict=1)

@frappe.whitelist()
def get_active_parties_of_item(item, party_type=None, date=None):
    # For Consumable Items, check balance > 0
    # Others, check in Renovation Contract

    # Select from Renovation Contract Item where Type != Consumable Contract
    # UNION
    # Select from RCCE and verify balance > 0

    if date:
        date = getdate(date)
    else:
        date = today()

    return frappe.db.sql(
        """
        SELECT
            cntr.party_type,
            cntr.party,
            cntr.contract_type,
            cntr_item.start_date,
            cntr_item.expiry_date,
            NULL as qty
        FROM
            `tabRenovation Contract` cntr
            JOIN `tabRenovation Contract Item` cntr_item
            ON cntr_item.parent = cntr.name
        WHERE
            cntr.docstatus = 1
            {party_condition}
            AND cntr_item.item_code = %(item)s
            AND cntr_item.contract_type != 'Consumable Contract'
            AND (
                CASE
                    WHEN cntr_item.expiry_date IS NOT NULL
                    THEN date(cntr_item.expiry_date) >= date(%(date)s)
                    ELSE TRUE
                END
            )
        
        UNION

        SELECT
            party_type,
            party,
            'Consumable Contract' as contract_type,
            start_date,
            expiry_date,
            SUM(qty) as qty
        FROM `tabRenovation Contract Consumable Entry`
        WHERE
            docstatus = 1
            {party_condition}
            AND item_code = %(item)s
            AND (
                CASE
                    WHEN expiry_date IS NOT NULL
                    THEN date(expiry_date) >= date(%(date)s)
                    ELSE TRUE
                END
            )
        GROUP BY
            party_type, party, item_code
        HAVING qty > 0
        """.format(party_condition=" AND party_type=%(party_type)s" if party_type else "")
    , {"item": item, "date": date, "party_type": party_type}, as_dict=1)

@frappe.whitelist()
def get_expired_contract_items(party_type, party):
    date = today()
    return frappe.db.sql("""
        SELECT
            item_code, qty, c.name as contract, ci.expiry_date
        FROM
            `tabRenovation Contract` c JOIN
            `tabRenovation Contract Item` ci
            ON c.name = ci.parent
        WHERE
            party_type=%(party_type)s AND party=%(party)s
            AND ci.expiry_date IS NOT NULL
            AND date(ci.expiry_date) < date(%(date)s)
            AND c.docstatus = 1
    """, {
        "date": date,
        "party_type": party_type,
		"party": party
    }, as_dict=1)

@frappe.whitelist()
def get_expiry_date(expiry_unit, expiry_value, posting_date=None):
    if not posting_date:
        posting_date = today()
    if expiry_unit == "Years":
        return add_years(posting_date, expiry_value)
    elif expiry_unit == "Months":
        return add_months(posting_date, expiry_value)
    elif expiry_unit == "Weeks":
        return add_days(posting_date, expiry_value*7)
    elif expiry_unit == "Days":
        return add_days(posting_date, expiry_value)
    return False
