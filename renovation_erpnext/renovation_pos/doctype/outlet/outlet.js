// Copyright (c) 2018, Leam Technology Systems and contributors
// For license information, please see license.txt

frappe.ui.form.on('Outlet', {
	refresh: function(frm) {
		frm.set_query("cash_account", (doc) => {
			return {
				filters: [
					["Account", "account_type", "in", ["Cash", "Bank"]],
					["Account", "root_type", "=", "Asset"],
					["Account", "is_group", "=",0],
					["Account", "company", "=", doc.company]
				]
			}
		});
		// Disable Reqd for Amount of Payment
		frm.set_df_property('amount', 'reqd', 0, frm.doc.name, 'payments')
		frm.set_df_property('base_amount', 'reqd', 0, frm.doc.name, 'payments')
	}
});
