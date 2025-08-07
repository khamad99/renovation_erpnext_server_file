// Copyright (c) 2018, Leam Technology Systems and contributors
// For license information, please see license.txt

frappe.ui.form.on('Return Request', {
	setup: function(frm) {
		frm.add_fetch('return_request_type', 'reason', 'additional_reasons')
	},
	refresh: function(frm) {

	}
});
