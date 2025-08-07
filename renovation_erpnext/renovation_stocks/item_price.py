import frappe

@frappe.whitelist()
def get_item_prices(items, priceLists=None, ignore_permissions=False):
	if type(items) is str:
		items = [items]
	if type(priceLists) is str:
		priceLists = [priceLists]

	filters = {}
	if items:
		filters["item_code"] = ["in", items]
	if priceLists:
		filters["price_list"] = ["in", priceLists]

	prices = frappe.get_list("Item Price", fields=["item_code", "price_list", "price_list_rate", "uom"], filters=filters, ignore_permissions=ignore_permissions)
	
	item_wise_prices = {}
	for price in prices:
		item_wise_prices[price.item_code] = item_wise_prices.get(price.item_code, {})
		item_wise_prices[price.item_code][price.price_list] = price.price_list_rate
		item_wise_prices[price.item_code]["{}_details".format(price.price_list)] = price
	
	return item_wise_prices

@frappe.whitelist()
def set_item_prices(items, deleteExisting = False):
	for item, pl_rate in items.items():
		existing_rates = frappe.get_list("Item Price", {"item_code": item})
		existing_rates = [x.name for x in existing_rates]
		for pl, rate in pl_rate.items():
			rateDoc = frappe.get_value("Item Price", {"item_code": item, "price_list": pl})
			if rateDoc:
				existing_rates.remove(rateDoc)
				frappe.set_value("Item Price", rateDoc, "price_list_rate", rate)
			else:
				newDoc = frappe.get_doc({
					"doctype": "Item Price",
					"price_list": pl,
					"item_code": item,
					"price_list_rate": rate
				})
				newDoc.insert()
		
		# deleteExisting
		if deleteExisting:
			for itemPrice in existing_rates:
				frappe.delete_doc("Item Price", itemPrice)