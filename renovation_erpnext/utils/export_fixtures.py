fixtures_filters = [
	{
		"dt": "Renovation Script",
		"filters": [
			["name", "in", [
				# Item
				"Item - Create Single Variant",
				"Item - Create Multiple Variants",
				"Item - Edit Prices",
				"Item - Row Status",
				"Item - Edit Stock",
				"Item - Manage Options",
				"Item - Pricing Rule",
				"Item - Show variants in Dashboard",
				"Item - Stock Dash",
				"ItemList - Show Variants checkbox",
				
				# Sales Order
				"Sales Order - Related Docs",
				"Sales Order - Make Invoice, Delivery, Payment",
				"Sales Order - Row Status",
				"Sales Order - Close Reopen",
				
				# Sales Invoice
				"Sales Invoice - Related Docs",
				"Sales Invoice - View Ledgers",
				"Sales Invoice - Make Return, Delivery, Payment",
				"Sales Invoice - Row Status",
				
				# Delivery Note
				"Delivery Note - Related Docs",
				"Delivery Note - View Ledgers",
				"Delivery Note - Make Invoice, Return",
				"Delivery Note - Row Status"
			]]
		]
	},
	{
		"dt": "Custom Field",
		"filters": [
			["app_name", "=", "renovation_erpnext"]
		]
	},
	{
		"dt": "Property Setter",
		"filters": [
			["app_name", "=", "renovation_erpnext"]
		]
	},
	{
		"dt": "Role",
		"filters": [
			["name", "in", [
				"Renovation Service Manager",
				"Renovation Service User"
			]]
		]
	},
	{
		"dt": "Renovation Report",
		"filters": [
			["name", "in", [
				"Stock Ledger",
				"General Ledger"
			]]
		]
	}
]
