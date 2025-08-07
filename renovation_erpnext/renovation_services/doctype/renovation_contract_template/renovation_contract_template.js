// Copyright (c) 2018, Leam Technology Systems and contributors
// For license information, please see license.txt

frappe.ui.form.on('Renovation Contract Template', {
	refresh(frm) {
		if (!frm.is_new()){
			frm.add_custom_button(__("Renovation Contract"), ()=> frm.events.make_contract(frm), __("Make"))
		}
	},
	make_contract(frm) {
		frappe.model.open_mapped_doc({
			method: "renovation_erpnext.renovation_services.doctype.renovation_contract_template.renovation_contract_template.make_contract",
			frm: frm
		})
	}
});
