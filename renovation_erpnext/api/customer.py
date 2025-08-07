import frappe
from six import string_types

@frappe.whitelist()
def get_customer(customer):
	customer = frappe.get_doc("Customer", customer)

	ret = {
		"name": customer.name,
		"customer_name": customer.customer_name,		
		"email_id": customer.email_id,
		"mobile_no": customer.mobile_no,
		"addresses": get_addresses(customer.name)
	}
	
	# append custom fields
	for c in get_customer_custom_fields():
		ret[c] = customer.get(c)
	
	return ret

# Customer
# 	.customer_primary_contact = Contact
# Contact
#	.user = User
#	.links = Dynamic Link(Customer)
# Address
#	.links = Dynamic Link(Customer)
# User
@frappe.whitelist(allow_guest=True)
def save_customer(args, customer=None):
	args = frappe._dict(args)
	frappe.log("save_customer")
	if customer:
		customer = frappe.get_doc("Customer", customer)
	elif not args:
		frappe.throw("Either customer or args is mandatory")
	else:
		customer = frappe.new_doc("Customer")
		customer.customer_name = args.customer_name
		customer.customer_group = "All Customer Groups"
		customer.type = "Company"
		customer.territory = "All Territories"
		customer.insert()

		
	if args.customer_name:
		customer.customer_name = args.customer_name
	
	# assign custom fields
	for c in get_customer_custom_fields():
		if c in args:
			customer.set(c, args.get(c))
	
	# To save as customer_primary_contact
	if args.get("mobile_no") or args.get("email_id") or args.get("username"):

		# email_id is mandatory for frappe
		# so lets check if current user has a proper one
		email_id = args.get("email_id")
		
		from frappe.utils import validate_email_add
		if not email_id or not validate_email_add(email_id):
			# lets make custom
			if args.get("username"):
				email_id = validate_email_add(args.get("username"))
			if not email_id:
				email_id = validate_email_add(str(args.get("mobile_no")).replace(" ", "").replace("+", "") + "@example.com")
		
		# Update the args so that any reference coming after this point is in sync
		args.email_id = email_id

		# lets update the Read Only fields
		if args.get("mobile_no"):
			customer.mobile_no = args.mobile_no
		
		if args.get("email_id"):
			customer.email_id = args.email_id

		customer.save()
		if customer.customer_primary_contact:
			if customer.get("email_id"):
				frappe.db.set_value("Contact", customer.customer_primary_contact, "email_id", customer.email_id)
			if customer.get("mobile_no"):
				frappe.db.set_value("Contact", customer.customer_primary_contact, "mobile_no", customer.mobile_no)

		# user
		if args.get("create_user"):
			if email_id:
				user = frappe.new_doc("User")
				user.first_name = customer.customer_name
				user.username = args.get("username")
				user.email = email_id
				user.mobile_no = args.get("mobile_no")
				user.send_welcome_email = 0
				user.language = args.get("language") or "en"
				
				customer_role = frappe.get_doc({
					"doctype": "Has Role",
					"parenttype": "User",
					"role": "Customer",
					"parentfield": "roles"
				})
				user.roles = [
					customer_role
				]
				user.insert()
				if customer.customer_primary_contact:
					frappe.db.set_value("Contact", customer.customer_primary_contact, "user", user.name)
	
	
	if args.get("addresses"):
		# all current addresses in system against this customer
		addr_names = get_all_customer_dynamic_links(customer.name, "Address")
		
		incoming_addr_names = [d.get("name", None) for d in args.addresses]
		# now delete addresses that arent present in incoming req
		# this can potentially make problems eg: Delivery Note
		for addr in addr_names:
			if addr not in incoming_addr_names:
				frappe.delete_doc("Address", addr)
		
		# now addresses are gone, update
		for addr in args.addresses:
			if addr.get("name", None): # existing addr
				e_addr = frappe.get_doc("Address", addr.get("name"))
				e_addr.update(addr)
				e_addr.save()
			else:
				# new doc
				n_addr = frappe.new_doc("Address")
				n_addr.update(addr)
				
				# link to customer
				l = frappe.new_doc("Dynamic Link")
				l.link_doctype = "Customer"
				l.link_name = customer.name
				n_addr.links = [l]
				
				n_addr.insert()
		
	
	return get_customer(customer.name)

@frappe.whitelist()
def delete_customer(customer, force=False):
	if isinstance(customer, string_types):
		customer = frappe.get_doc("Customer", customer)
	
	customer.customer_primary_contact = None
	customer.email_id = None # Necessary to prevent Customer doctype from regenerating Contact
	customer.mobile_no = None
	customer.save()
	
	contacts = get_all_customer_dynamic_links(customer.name, "Contact")
	for c in contacts:
		# delete User
		usr = frappe.get_value("Contact", c, "user")
		frappe.delete_doc("Contact", c, force=force)
		
		if usr:
			frappe.delete_doc("User", usr, force=force)
	
	addresses = get_all_customer_dynamic_links(customer.name, "Address")
	for a in addresses:
		frappe.delete_doc("Address", a, force=force)
	
	frappe.delete_doc(customer.doctype, customer.name, force=force)

def get_all_customer_dynamic_links(customer_name, link_doctype):
	a = frappe.get_list(link_doctype, [
			["Dynamic Link", "link_doctype", "=", "Customer"],
			["Dynamic Link", "link_name", "=", customer_name],
			["Dynamic Link", "parenttype", "=", link_doctype]])
	return [d.name for d in a]

def get_customer_custom_fields():
	return [x.fieldname for x in frappe.get_all("Custom Field", filters={"dt": "Customer"}, fields=["fieldname"])]

def user_validate(doc, method):
	def add_customer_role(user):
		contact = frappe.get_value("Contact", filters={"user": user.name})
		if contact:
			# get customer
			customer = frappe.get_value("Dynamic Link", filters={"parent": contact, "parenttype": "Contact"}, fieldname="link_name")
			if customer:
				# check if customer role applied..
				if len(list(set(d for d in user.get("roles") if d.role == "Customer"))) == 0:
					# no customer roles
					
					# manual sql entry
					from frappe.model.naming import make_autoname
					from frappe.utils import now
					
					new_name = make_autoname('hash', 'Has Role')
					idx = len(user.roles)
					
					frappe.db.sql("""
						INSERT INTO `tabHas Role`
						(name, creation, modified, modified_by, owner, docstatus, parent, parentfield, parenttype, idx, role)
						VALUES
						(%(name)s, %(time)s, %(time)s, %(owner)s, %(owner)s, 0, %(parent)s, 'roles', 'User', %(idx)s, 'Customer');
					""", {
						"time": now(),
						"name": new_name,
						"parent": user.name,
						"owner": "Administrator",
						"idx": idx
					})
					
					# refetch and save
					user = frappe.get_doc("User", user.name)
					user.save()
	
	if doc.doctype == "User":
		add_customer_role(doc)
	if doc.doctype == "Customer":
		for c in frappe.get_all("Dynamic Link", fields=["parent"], filters={"parenttype": "Contact", "link_name": doc.name}):
			c = c.parent
			user = frappe.db.get_value("Contact", c, "user")
			if user:
				user = frappe.get_doc("User", user)
				add_customer_role(user)

@frappe.whitelist()
def get_addresses(customer):
	if not customer:
		return []
	if not isinstance(customer, string_types):
		frappe.throw("Please send customer name")
	# addresses
	addr_names = get_all_customer_dynamic_links(customer, "Address")
	return [frappe.get_doc("Address", addr).as_dict() for addr in addr_names]

@frappe.whitelist()
def get_invoices(customer, from_date=None, to_date=None, company=None):
	filters = {
		"customer": customer
	}
	if from_date and to_date:
		filters['posting_date'] = ('between', [from_date, to_date])
	elif from_date:
		filters['posting_date'] = ('>=', from_date)
	elif to_date:
		filters['posting_date'] = ('<=', to_date)
	if company:
		filters['company'] = company
	fields = ['`tabSales Invoice Item`.item_code', 'name']
	return frappe.get_all("Sales Invoice", filters=filters, fields=fields, as_list=True, order_by="name asc")

@frappe.whitelist(allow_guest=True)
def get_customers_by(mobile_no=None, email_id=None):
	or_filters = []
	if mobile_no:
		or_filters.append(['mobile_no', '=', mobile_no])
	if email_id:
		or_filters.append(['email_id', '=', email_id])
	
	if len(or_filters) == 0:
		return []

	contacts = frappe.db.get_all('Contact', or_filters=or_filters)
	if len(contacts) == 0:
		return []
	
	return frappe.db.get_all('Dynamic Link', fields=['link_name as customer'], filters={
		'parenttype': 'Contact',
		'link_doctype': 'Customer',
		'parent': ['IN', [c.name for c in contacts]]
	})


@frappe.whitelist()
def get_customer_user(customer):
	user = frappe.db.sql(""" select `tabContact`.user from `tabContact`, `tabDynamic Link`
		where `tabContact`.name = `tabDynamic Link`.parent and `tabDynamic Link`.link_name = %(customer)s
		and `tabDynamic Link`.link_doctype = 'Customer' order by `tabContact`.is_primary_contact desc limit 1""", {'customer': customer})
	return user[0][0] if len(user) else None
