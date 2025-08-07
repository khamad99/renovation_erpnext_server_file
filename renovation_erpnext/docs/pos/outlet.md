## Outlets
Outlets are places where sales happen similar to Branches. An outlet may have single/multiple warehouse and POS Counters attached.

Regarding mode of payments, a realistic outlet will have cash drawer, debit/credit cards or maybe some bank cheques. Since only ***one*** mode of payment is required to represent the cash drawer at a counter, the field `cash_drawer_mop` can be used to select it. Do not include it in `outlet.mode_of_payments` if selected in `outlet.pos_counter`.
Each POS Counter maybe opened/closed seperately.

```
{
  name: Outlet A
  default_pos_profile: ______
  pos_counters: [
    ...
    { counter_name: Data, cash_drawer_mop, default_warehouse }
    ...
  ]
  mode_of_payments: [
    ...
    { default: 1, mop: ___ }
    ...
  ]
  warehouses: [
    ...
    { default: 1, warehouse: _____ }
    ...
  ]
}
```

### POS Profiles
For now, we shall ignore this

### POS Counters
An outlet will have multiple counters. Each may have default mode of payment and a default warehouse to sell from, optionally

### Opening and Closing Entries
Doctype `Opening Closing` is used for this purpose.
Tasks to accomplish:
- Do both stock and mode of payment cross checking in one dt
- Do stock seperately when a single outlet has multiple warehoues
- Check only one mode of payment per Opening Closing or more than one as per the client policy, for eg. each POS Counter may open and close from the pos itself (only one mode of payment) or a manager makes a single opening closing entry that from what he collected from all the counters.
- Prevent opening of same mode of payment or warehouse; even though across outlets which shouldnt happen theoretically

```
{
  outlet: ____
  accounts: [
    {
      mode_of_payment: Cash
      last_closing_amount: 
      amount_transacted_after_last_closing:
      opening_amount:
      opening_difference:
      opening_notes: 
      
      total_sales:
      other_deposits:
      total_expenses:
      other_withdrawals:

      closing_amount:
      closing_difference:
      closing_notes:
    }
  ]

  warehouse: // default to use across items
  stocks: [
    {
      item_code:
      last_closing_qty:
      qty_transacted_after_last_closing:
      opening_qty:
      opening_difference:
      opening_notes:

      total_qty_sold:
      other_qty_issues:
      total_qty_received:
      other_qty_receipts:

      closing_qty:
      closing_difference:
      closing_notes:

      warehouse
    }
  ]
}
```

#### Opening Closing Workflow
A new doc with outlet, opening_date and time is created and kept at `docstatus = 0`, and on submission, closing details are required to complete the document. We allow multiple opening and closing per outlet. The only constraint is that no two document for a `Mode of Payment` or a `Warehouse` stays open together.  

Do not allow saving a document if:
* There exists another document with `docstatus = 0` for the same Mode of Payment or Warehouse regardless of the Outlet specified.
* ...

`on_validate`:
* Check for already opened document for the same Mode of Payment or Warehouse
* Fetch last closing details (simply take from the prev. doc for the same Mode of Payment / Warehouse)
* Fetch details of transactions done after last closing (JE or SL after closing)
* Verify opening_amount is specified
* Calculate in the opening_difference

`on_submit`:
* Fetch details of all the sales, expenses, other transactions from opening time to closing time and put it in
(Sales-Sales Invoice, Delivery Note. Expenses-any GL with debit acc type Expense, OtherDeposits and Withdrawals-everything else, similarly for Stock)
* Verify if closing_amount is specified
* Fill in the missing values.

```
# Each row in opening_closing.accounts is aimed at a mode of paymeny
# Get all GL Entry made against mop.account
###
  IF gl.debit > 0:
    IF gl.voucher_type = Sales Invoice:
      add to total_sales
    IF gl.voucer_type = Payment Entry: (is it best checked with against = Customer ?)
      IF done against a sale, add to total_sales
    ELSE add to other_deposits
  
  
  ELSE IF gl.credit > 0:
    IF gl.voucher_type = Expense Entry:
      add to total_expenses
    ELSE add to other_withdrawals

  similarly for warehouses (opening_closing.stocks)
  total_qty_sold: Delivery Note + Sales Invoice (update_stock)
  other_qty_issues: other_Other SL entries

  total_qty_received: Sales Return
  other_qty_receipts: Purchases + Other SL entries
###
```

## Should we be making correction GL and SL entries ?
As of now, its not done. We will have a look at this when we have a client with such requirements