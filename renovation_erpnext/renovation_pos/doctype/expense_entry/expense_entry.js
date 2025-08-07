// Copyright (c) 2018, Leam Technology Systems and contributors
// For license information, please see license.txt

frappe.ui.form.on('Expense Entry', {
	refresh: function(frm) {
		if (frm.doc.__islocal) {
			frm.set_value("posting_date", frappe.datetime.get_today());
			frm.set_value("posting_time", frappe.datetime.now_time());
		}
		
		frm.set_query("credit_account", (doc) => {
			return {
				filters: [
					["Account", "account_type", "in", ["Cash", "Bank"]],
					["Account", "root_type", "=", "Asset"],
					["Account", "is_group", "=",0],
					["Account", "company", "=", doc.company]
				]
			}
		});
		frm.events.show_general_ledger(frm);
	},
	validate: (frm) => {
		frm.events.calculate_totals(frm);
	},
	calculate_totals: (frm) => {
		let expenses = 0;
		frm.doc.expenses.forEach((doc) => {
			expenses += doc.amount;
		});
		frm.set_value("total_expense", expenses);
	},
	show_general_ledger: function(frm) {
		if(frm.doc.docstatus==1) {
			frm.add_custom_button(__('Ledger'), function() {
				frappe.route_options = {
					"voucher_no": frm.doc.name,
					"from_date": frm.doc.posting_date,
					"to_date": frm.doc.posting_date,
					"company": frm.doc.company,
					group_by_voucher: 0
				};
				frappe.set_route("query-report", "General Ledger");
			}, "fa fa-table");
		}
	}
});

frappe.ui.form.on('Expense Entry Item', {
	expenses_remove: (frm) => {
		frm.events.calculate_totals(frm);
	},
	amount: (frm) => {
		frm.events.calculate_totals(frm);
	},
	expense_type: (frm, cdt, cdn) => {
		var d = locals[cdt][cdn];
		if(!frm.doc.company) {
			d.expense_type = "";
			frappe.msgprint(__("Please set the Company"));
			frm.refresh_fields();
			return;
		}

		if(!d.expense_type) {
			return;
		}

		return frappe.call({
			method: "renovation_erpnext.renovation_pos.doctype.expense_entry.expense_entry.get_expense_type_account",
			args: {
				"expense_type": d.expense_type,
				"company": frm.doc.company
			},
			callback: function(r) {
				if (r.message) {
					d.expense_account = r.message.account;
					frm.refresh_field('expense_account', d.name, d.parentfield)
				}
			}
		});
	}
});
