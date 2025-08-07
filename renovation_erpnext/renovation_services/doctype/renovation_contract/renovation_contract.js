// Copyright (c) 2018, Leam Technology Systems and contributors
// For license information, please see license.txt

frappe.ui.form.on('Renovation Contract', {
	onload: function(frm) {
		frm.set_df_property('amount', 'depends_on', false, frm.doc.name, 'payments')
		frm.set_df_property('defalut', 'in_list_view', false, frm.doc.name, 'payments')
	},
	refresh: function (frm) {
		if (frm.doc.__islocal) {
			frm.add_custom_button(__("Get From Template"), () => frm.events.get_from_template(frm))
		}
		frm.toggle_display('rounding_adjustment', frm.doc.rounding_adjustment)
		frm.toggle_display('rounded_total', frm.doc.rounded_total)
	},
	get_from_template: function (frm) {
		if (!frm.template_dialog) {
			frm.template_dialog = new frappe.ui.Dialog({
				title: __("Get From Template"),
				fields: [
					{
						fieldname: 'tempalte',
						fieldtype: 'Link',
						options: 'Renovation Contract Template',
						reqd: 1,
						label: __("Renovation Contract Tempalte")
					}
				]
			})
			frm.template_dialog.set_primary_action(__("Get"), function (values) {
				if (!values.tempalte)
					return;
				frm.called_customer_method = true
				erpnext.utils.map_current_doc({
					method: "renovation_erpnext.renovation_services.doctype.renovation_contract_template.renovation_contract_template.make_contract",
					doctype: 'Renovation Contract Tempalte',
					source_name: values.tempalte
				})
				frm.template_dialog.hide()
			})
		}
		frm.template_dialog.show()
	}
});
