# Customer API
`renovation_erpnext.api.customer`
- get_customer(customer_name)
- save_customer(customer=None, args=None)

## Get Customer
Use `renovation_erpnext.api.customer.get_customer` to get customer infos.
#### Inputs
- Customer
```
rcore.call(
    {
        cmd: "renovation_erpnext.api.customer.get_customer",
        customer: "Customer A", // docname of customer
    }
)
.then(r => {
    // r.success
	// check r.data.message <-- save this
	console.log(r);
});
```
Eg. Response of `r.data.message`
```
{
   "dob":"1995-12-31",
   "email_id":"a@b.com",
   "addresses":[
      {
         "email_id":null,
         "creation":"2018-09-20 23:23:09.073363",
         "pincode":null,
         "doctype":"Address",
         "county":null,
         "is_your_company_address":0,
         "owner":"Administrator",
         "address_line2":null,
         "city":"VVVV",
         "address_line1":"AAA",
         "modified_by":"Administrator",
         "address_title":"Customer A",
         "is_primary_address":0,
         "state":null,
         "docstatus":0,
         "address_type":"Billing",
         "fax":null,
         "parent":null,
         "phone":null,
         "name":"Customer A-Billing-1",
         "idx":0,
         "country":"Saudi Arabia",
         "modified":"2018-09-20 23:23:09.073363",
         "is_shipping_address":0,
         "parenttype":null,
         "parentfield":null
      }
   ],
   "mobile_no":"+96645454544",
   "customer_name":"Customer ABC"
}
```

## Create New Customer
### Inputs
- args
    - create_user: 1  
    This ensures that `User` record will be created for this customer.  
    This enabled login capability
```
rcore.call(
    {
        cmd: "renovation_erpnext.api.customer.save_customer",
        args: {
            customer_name: "Customer ABC",
            create_user: 1, // SO USER WILL BE CREATED
            mobile_no: "0096645454544", // please use a standard throughout the appCodeName
            email_id: "a@b.com",
            addresses: [
                {
                    name: "Address One", // leave blank if new address
                    city: "Riyadh",
                    address_type: "Shipping", // MANDATORY // check available address types below
                    address_line1: "____",
                    address_line2: "_____",
					pincode: "..." // optional
                    country: "Saudi Arabia" // mandatory,
                    is_primary_address: 0 or 1, // if preferred Billing Address
                    is_shipping_address: 0 or 1, // if preferred Shipping Address
                }
            ]
        }
    }
)
```

## Save Customer Details
Saving Customer details, along with address is a bit hectic. Everything is spread out here and there.  
**Please Note that customer docname is required to make changes to existing customer. The docname is returned upon successful login, it is that value which is used throughout Sales Invoices and Orders.**
#### Inputs
- Customer DocName
- Customer Name
- Mobile
- Email
- Addresses

After saving, the response `r.data.message` will be new `get_customer_details` mentioned above
Do update your variables with the new object so next time when you save, things work smooth
Else there will be a chance for failure or data hazards
eg. `Renovation Core` Code
```
rcore.call(
    {
        cmd: "renovation_erpnext.api.customer.save_customer",
        customer: "Customer A", // docname of customer // EMPTY IF SAVING NEW
        args: {
            customer_name: "Customer ABC",
            mobile_no: "0096645454544", // please use a standard throughout the appCodeName
            email_id: "a@b.com",
            addresses: [
                {
                    name: "Address One", // leave blank if new address
                    city: "Riyadh",
                    address_type: "Shipping", // MANDATORY // check available address types below
                    address_line1: "____",
                    address_line2: "_____",
					pincode: "..." // optional
                    country: "Saudi Arabia" // mandatory,
                    is_primary_address: 0 or 1, // if preferred Billing Address
                    is_shipping_address: 0 or 1, // if preferred Shipping Address
                },
                {
                    // ...
                    // address 2
                }
            ]
        }
    }
)
.then(r => {
    // r.success
    console.log(r);
});
```

#### Available Address Types:
```
Billing, Shipping, Office, Personal, Plant
Postal, Shop, Subsidiary, Warehouse
Current, Permanent, Other
```

## Get Bank Accounts for Bank Transfer / Payment
```
core.call({
    cmd: "aljanoub_erpnext.api.get_bank_accounts_mode_of_payments"
})
.then(r => {
    console.log(r.data.message)
}

Gives:
[
   {
      "mode_of_payment":"Bank A",
      "account_paid_to":"Cash - JEL"
   },
   {
      "mode_of_payment":"تحويل بنكي",
      "account_paid_to":"Cash - JEL"
   }
]
```