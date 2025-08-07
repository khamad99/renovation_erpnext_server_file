# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from . import __version__ as app_version
from .utils import fixtures_filters

app_name = "renovation_erpnext"
app_title = "Renovation-ERPNext Integration"
app_publisher = "Leam Technology Systems"
app_description = "Renovation-ERPNext Integration App"
app_icon = "octicon octicon-file-directory"
app_color = "grey"
app_email = "help@leam.ae"
app_license = "MIT"

clear_cache = "renovation_erpnext.clear_cache"
renovation_login_response = "renovation_erpnext.append_user_info_to_response"

required_apps = ['renovation_core']

# Includes in <head>
# ------------------
fixtures = [
    {
		"dt": "Custom Field",
		"filters": [["app_name", "=", "renovation_erpnext"]]
    },
    {
		"dt": "Property Setter",
		"filters": [["app_name", "=", "renovation_erpnext"]]
    }
]
fixtures.extend(fixtures_filters)

# include js, css files in header of desk.html
# app_include_css = "/assets/renovation_erpnext/css/renovation_erpnext.css"
app_include_js = "assets/js/renovation_erpnext.js"

# include js, css files in header of web template
# web_include_css = "/assets/renovation_erpnext/css/renovation_erpnext.css"
# web_include_js = "/assets/renovation_erpnext/js/renovation_erpnext.js"

# include js in page
page_js = {"permission-manager" : "public/js/permission_manager.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}
treeviews = ["Outlet"]

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
#	"Role": "home_page"
# }

# Website user home page (by function)
# get_website_user_home_page = "renovation_erpnext.utils.get_home_page"

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Installation
# ------------

# before_install = "renovation_erpnext.install.before_install"
after_install = "renovation_erpnext.install.after_install"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "renovation_erpnext.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
#	}
# }
doc_events = {
	"File": {
		"on_update": "renovation_erpnext.doc_events.file.on_update",
		"before_insert": "renovation_erpnext.doc_events.file.before_insert",
		"after_delete": "renovation_erpnext.doc_events.file.after_delete"
	},
	"Item": {
		"validate": "renovation_erpnext.doc_events.item.validate",
		"on_update": "renovation_erpnext.doc_events.item.on_update"
	},
	"Stock Ledger Entry": {
		"on_submit": "renovation_erpnext.doc_events.stock_ledger_entry.on_submit",
		"on_cancel": "renovation_erpnext.doc_events.stock_ledger_entry.on_cancel"
	},
	"Bin": {
		"on_change": "renovation_erpnext.doc_events.bin.on_change",
	},
	"Item Price": {
		"on_change": "renovation_erpnext.doc_events.item_price.on_update",
		"on_update": "renovation_erpnext.doc_events.item_price.on_update"
	},
	"Pricing Rule": {
		"before_save": "renovation_erpnext.doc_events.pricing_rule.on_update"
	},
	
	# Renovation Script clear meta cache
	"Renovation Script": {
		"validate": "renovation_erpnext.doc_events.renovation_script.validate"
	},
	
	# Following are because of frappe bug ignoring child docs on insert from Guest
	"Customer": {
		"on_update": "renovation_erpnext.api.customer.user_validate"
	},
	"User": {
		"after_insert": "renovation_erpnext.api.customer.user_validate",
		"validate": "renovation_erpnext.api.customer.user_validate"
	},
	"Sales Invoice": {
		"validate": "renovation_erpnext.doc_events.invoice.validate",
		"on_submit": "renovation_erpnext.doc_events.invoice.on_submit"
	},
	"Sales Order": {
		"validate": "renovation_erpnext.doc_events.sales_order.validate"
	}
}

# Scheduled Tasks
# ---------------

scheduler_events = {
# 	"all": [
# 		"renovation_erpnext.tasks.all"
# 	],
# 	"daily": [
# 		"renovation_erpnext.tasks.daily"
# 	],
# 	"hourly": [
# 		"renovation_erpnext.tasks.hourly"
# 	],
# 	"weekly": [
# 		"renovation_erpnext.tasks.weekly"
# 	]
# 	"monthly": [
# 		"renovation_erpnext.tasks.monthly"
# 	]

	"daily_long": [
		"renovation_erpnext.renovation_erpnext_integration.doctype.gdrive_backup_settings.gdrive_backup.take_backups_daily",
		"renovation_erpnext.renovation_erpnext_integration.doctype.gdrive_backup_settings.gdrive_backup.delete_backups_daily",
	],
	"weekly_long": [
		"renovation_erpnext.renovation_erpnext_integration.doctype.gdrive_backup_settings.gdrive_backup.take_backups_weekly",
	]
}

# Testing
# -------

# before_tests = "renovation_erpnext.install.before_tests"

# Overriding Whitelisted Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "renovation_erpnext.event.get_events"
# }
override_whitelisted_methods = {
	"erpnext.controllers.accounts_controller.get_default_taxes_and_charges": "renovation_erpnext.api.taxes.get_default_taxes_and_charges"
}

