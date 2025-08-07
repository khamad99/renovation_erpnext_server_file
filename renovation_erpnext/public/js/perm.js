
const rights = frappe.perm.rights
rights.push("recursive_delete")
$.extend(frappe.perm, {
	rights: rights
})