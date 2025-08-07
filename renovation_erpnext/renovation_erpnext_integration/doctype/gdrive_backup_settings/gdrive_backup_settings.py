# -*- coding: utf-8 -*-
# Copyright (c) 2019, Leam Technology Systems and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import frappe
from frappe.model.document import Document

class GDriveBackupSettings(Document):
	@property
	def get_redirect_uris(self):
		return [x.uri for x in self.redirect_uris or []] or ["urn:ietf:wg:oauth:2.0:oob"]

	def get_access_from_google_drive(self):
		from .gdrive_backup import GDriveBackup
		try:
			d = GDriveBackup()
			d.build_connection()
			frappe.msgprint("Successfully Connect with Google")
		except Exception as e:
			frappe.msgprint("!Sorry, Faild to Connect with Google")