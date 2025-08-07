from __future__ import print_function
import pickle
import os.path
from googleapiclient.discovery import build, MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from frappe.utils import get_site_path, get_host_name, get_backups_path, get_files_path, cstr, encode, cint, split_emails
from frappe.utils.backups import new_backup
import frappe
from frappe.utils.password import get_decrypted_password
from six import string_types, text_type
from mimetypes import guess_type

ignore_list = [".DS_Store"]


class GDriveBackup():
	SCOPES = [
		'https://www.googleapis.com/auth/drive.file'
	]

	def __init__(self, host_name=None):
		self.settings = frappe.get_single("GDrive Backup Settings")
		self.settings.min_backup_keep = cint(self.settings.min_backup_keep) * 3
		self.creds = None
		self.conn = None
		self.host_name = host_name or get_host_name()
		# This Property Still not working it can be work leater.
		self.site_path = os.path.abspath(get_site_path('..', self.host_name))
		self.base_parent = 'Apps/{}'.format(self.host_name)
		self.db_parent = self.base_parent # + '/Databases'
		self.files_parent = self.base_parent + '/Files'
		# self.build_connection()

	def get_installed_dict(self):
		return {
			"installed": {
				"client_id": self.settings.client_id,
				"project_id": self.settings.project_id,
				"auth_uri": self.settings.auth_uri,
				"token_uri": self.settings.token_uri,
				"auth_provider_x509_cert_url": self.settings.auth_provider_x509_cert_url,
				"client_secret": get_decrypted_password(self.settings.doctype, self.settings.name, 'client_secret'),
				"redirect_uris": self.settings.get_redirect_uris
			}
		}

	def get_creds(self):
		if self.creds:
			return self.creds
		creds = None
		if os.path.exists(get_site_path('token.pickle')):
			with open(get_site_path('token.pickle'), 'rb') as token:
				creds = pickle.load(token)

		if not creds or not creds.valid:
			if creds and creds.expired and creds.refresh_token:
				creds.refresh(Request())
			else:
				flow = InstalledAppFlow.from_client_config(
					self.get_installed_dict(), self.SCOPES)
				creds = flow.run_console()
			# Save the credentials for the next run
			with open(get_site_path('token.pickle'), 'wb') as token:
				pickle.dump(creds, token)
		self.creds = creds
		return self.creds

	def build_connection(self):
		if not self.creds:
			self.get_creds()
		if self.creds:
			self.conn = build('drive', 'v3', credentials=self.creds)

	def get_test_data(self):
		if not self.conn:
			print(
				"No Connection Found. Please build connection with Google API before run this.")
			return
		results = self.conn.files().list(
			pageSize=10, fields="nextPageToken, files(id, name)").execute()
		items = results.get('files', [])

		if not items:
			print('No files found.')
		else:
			print('Files:')
			for item in items:
				print(u'{0} ({1})'.format(item['name'], item['id']))

	def upload_file(self, filename, full_path=None, parent=None, mimtype='application/vnd.google-apps.folder', uploadType="resumable", parent_id=None):
		file_metadata = {
			'name': filename,
			'mimeType': mimtype,
			'uploadType': uploadType
		}
		last_parent = None
		if parent and isinstance(parent, string_types):
			parent = parent.split('/')
		last_parent = parent_id or self.closest_parent_id(parent)
		if last_parent:
			file_metadata['parents'] = [last_parent]
		media_body = None
		if full_path and mimtype != "application/vnd.google-apps.folder":
			media_body = MediaFileUpload(
				full_path, mimetype=mimtype, resumable=True)
		if media_body:
			file = self.conn.files().create(
				body=file_metadata, media_body=media_body, fields='id')
		else:
			file = self.conn.files().create(body=file_metadata, fields='id')
		try:
			file = file.execute()
			return file.get('id')
		except Exception as e:
			frappe.log_error(e)
			print ("!Sorry Un able to create")

	def closest_parent_id(self, parents):
		if not parents:
			return None
		last_parent_id = None
		for p in parents:
			if not p:
				continue
			id = self.file_id(p, last_parent_id)
			if not id:
				id = self.upload_file(
					p, parent_id=last_parent_id, uploadType='media')
			if id:
				last_parent_id = id
		return last_parent_id

	def file_id(self, filename, parent=None):
		q = "name='{}'".format(filename)
		if parent:
			if not isinstance(parent, list):
				parent = [parent]
			q += " and parents ='{}'".format("', '".join(parent))
		qr = self.conn.files().list(q=q, fields="files(id)", pageSize=1).execute()
		r = qr.get('files', [])
		if not r:
			return None
		return r[0]['id']

	def db_backup(self):
		backup = new_backup(ignore_files=False if self.settings.enable_file_backup else True)
		paths = [backup.backup_path_db]
		if self.settings.enable_file_backup:
			paths.append(backup.backup_path_files)
			paths.append(backup.backup_path_private_files)
		
		self.upload_files(paths)

	def upload_files(self, filePaths=[]):
		for path in filePaths:
			basename = os.path.basename(path);
			mime_type = guess_type(basename)[0]
			if mime_type:
				self.upload_file(basename, path, self.base_parent, mime_type)
			else:
				self.upload_file(basename, path, self.base_parent)

	# prev. file upload method (individual)
	def _upload_files(self):
		did_not_upload, error_log = [], []
		self.upload_from_folder(get_files_path(
		), self.files_parent + "/public/files", did_not_upload, error_log)
		self.upload_from_folder(get_files_path(
			is_private=1), self.files_parent + "/private/files", did_not_upload, error_log)
		return did_not_upload, list(set(error_log))

	def upload_from_folder(self, path, drive_parent, did_not_upload, error_log):
		if not os.path.exists(path):
			return
		path = text_type(path)
		if isinstance(drive_parent, string_types):
			drive_parent = drive_parent.split('/')
		last_parent = self.closest_parent_id(drive_parent)
		data = self.conn.files().list(fields='files(name, id, size)',
							   q='parents="{}"'.format(last_parent)).execute()
		response = data.get('files', [])
		existing_files_list = [cstr(r['name'])+cstr(r['size'])
									for r in response]
		for root, directory, files in os.walk(path):
			for filename in files:
				filename = cstr(filename)
				filepath = os.path.join(root, filename)

				if filename in ignore_list:
					continue

				checkname = filename + cstr(os.stat(encode(filepath)).st_size)
				if checkname in existing_files_list:
					continue
				try:
					self.upload_file(filename, filepath, mimtype=guess_type(
						filename)[0], parent_id=last_parent)
				except Exception:
					did_not_upload.append(filepath)
					error_log.append(frappe.get_traceback())

	def take_backup(self):
		if not self.settings.enabled:
			return
		if not self.conn:
			self.build_connection()
		self.db_backup()
		error_logs = None
		if not error_logs:
			self.send_email(False, error_status=error_logs)
		else:
			self.send_email(True)

	def delete_db_backups(self):
		if not (self.settings.enabled and self.settings.enable_delete and cint(self.settings.min_backup_keep) > 0):
			return
		if not self.conn:
			self.build_connection()
		last_parent = self.closest_parent_id(self.base_parent.split('/'))
		data = self.conn.files().list(fields='files(id, modifiedTime)',
							   q='parents="{}"'.format(last_parent)).execute()
		results = data.get('files', [])
		dict_obj = {}
		for x in results:
			dict_obj[x['modifiedTime']] = x['id']
		if len(dict_obj) > cint(self.settings.min_backup_keep):
			resurved = sorted(dict_obj.keys(), reverse=True)[
							  :cint(self.settings.min_backup_keep)]
			batch = self.conn.new_batch_http_request(
				callback=self.back_action_callback)
			for x, y in dict_obj.items():
				if x in resurved:
					continue
				batch.add(self.conn.files().delete(fileId=y))
			batch.execute()

	def back_action_callback(self, request_id, response, exception):
		print(response)
		if exception:
			frappe.log_error(exception)
			if cint(self.settings.send_email_for_delete_backup):
				self.send_email(False, "Delete", exception)
		else:
			if cint(self.settings.send_email_for_delete_backup):
				self.send_email(True, "Delete")

	def send_email(self, success, purpose='Upload', error_status=None):
		if success:
			if not cint(self.settings.send_email_for_successful_backup):
				return

			subject = "Backup {0} Successful"
			message = """<h3>Backup {0}ed Successfully</h3><p>Hi there, this is just to inform you
			that your backup was successfully {0}ed to your Google Drive account. So relax!</p>
			""".format(purpose)

		else:
			subject = "[Warning] Backup {0} Failed"
			message = """<h3>Backup {0} Failed</h3><p>Oops, your automated backup to Google Drive
			failed.</p>
			<p>Error message: <br>
			<pre><code>{1}</code></pre>
			</p>
			<p>Please contact your system manager for more information.</p>
			""".format(purpose, error_status)

		if not frappe.db:
			frappe.connect()

		recipients = split_emails(self.settings.send_notifications_to)
		frappe.sendmail(recipients=recipients,
						subject=subject, message=message)


def delete_backups_daily():
	d = GDriveBackup()
	d.delete_db_backups()


def take_backups_daily():
	take_backups_if("Daily")

def take_backups_weekly():
	take_backups_if("Weekly")

def take_backups_if(freq):
	if frappe.db.get_value("GDrive Backup Settings", None, "backup_frequency") == freq:
		d = GDriveBackup()
		d.take_backup()
