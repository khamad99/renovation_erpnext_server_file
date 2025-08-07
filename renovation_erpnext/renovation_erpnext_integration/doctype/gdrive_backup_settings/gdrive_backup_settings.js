// Copyright (c) 2019, Leam Technology Systems and contributors
// For license information, please see license.txt

frappe.ui.form.on('GDrive Backup Settings', {
	refresh: function(frm) {
		if (typeof frm.doc.redirect_uris === "undefined" || frm.doc.redirect_uris.length < 1) {
			frm.events.set_default_uris(frm)
		}
	},
	set_default_uris: function (frm) {
		["urn:ietf:wg:oauth:2.0:oob", "http://localhost"].forEach((uri)=>{
			frm.add_child('redirect_uris', {'uri': uri})
		})
		frm.refresh_field('redirect_uris')
	}
});
