import frappe, json
import firebase_admin
from firebase_admin import credentials
from firebase_admin import messaging

"""
Targets
- All (including Guests)
- Roles
- User

Each FCM will call register_client on start, which will be stored in frappe.defaults
"""

fcm_defaults_key = "fcm_reg_tokens"
firebase_app = None

@frappe.whitelist(allow_guest=True)
def register_client(token, user=None):
  if not user:
    user = frappe.session.user if frappe.session else "Guest"
  
  tokens = get_client_tokens(user)
  if token not in tokens:
    tokens.append(token)
    frappe.defaults.set_user_default(fcm_defaults_key, json.dumps(tokens), user)

def get_client_tokens(user=None):
  if not user:
    user = frappe.session.user if frappe.session else "Guest"
  return json.loads(frappe.defaults.get_user_default(fcm_defaults_key, user) or "[]")

def notify_via_fcm(target, title, body, roles=None, users=None):
  frappe.enqueue("renovation_erpnext.utils.fcm._notify_via_fcm", target=target, title=title, body=body, roles=roles, users=users)

def _notify_via_fcm(target, title, body, roles=None, users=None):
  doc = frappe.get_doc({
    "doctype": "Notification Log",
    "title": title,
    "body": body,
    "target": target,
    "roles": ", ".join(roles or []),
    "users": ", ".join(users or [])
  })
  tokens = get_tokens_for(target, roles, users)
  print("Notifying tokens: ", tokens)
  data = {
    "title": title,
    "body": body
  }
  responses = send_fcm_message(tokens, data)
  doc.insert()

def get_tokens_for(target, roles=None, users=None):
  filters = {
    "defKey": fcm_defaults_key
  }
  if target == "Roles":
    users = [x.owner for x in frappe.db.get_all("Has Role", fields=["distinct owner"], filters={"role": ["IN", roles or []]})]
    target = "Users"
  
  if target == "Users":
    filters["parent"] = ["IN", users or []]
  
  tokens = []
  for token_json in frappe.db.get_all("DefaultValue", fields=["defValue"], filters=filters):
    try:
      tokens.extend(json.loads(token_json.defValue or "[]"))
    except:
      pass
  return tokens

def send_fcm_message(tokens, data):
  global firebase_app
  if not firebase_app:
    cred = credentials.Certificate("leam-renovation-firebase-adminsdk-cred.json")
    firebase_app = firebase_admin.initialize_app(cred)

  fcm_responses = []
  for token in tokens:
    # python doesnt support FCM multicast
    # https://firebase.google.com/docs/admin/setup
    
    msg = messaging.Message(data=data, token=token)
    response = messaging.send(message=msg, app=firebase_app)
    fcm_responses.append(response)

  print("FCM Response: ", fcm_responses)
  return fcm_responses

    