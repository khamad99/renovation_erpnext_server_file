# Item POS Options

## Use Case
In POS, often there are optional items that can go along with other Items, for eg: Extra Cheese on a Burger. Here Extra Cheese is an independent Stock Item and needs to be linked to the Burger somehow. Also stock should be reduced, it should be priced and should be printed under that particular Burger, not with the other Burger

## Challenges
- Optional Items are stock item  
So they should be normal `Item` documents.
- Reduce the stock with Invoice and revert on Cancel  
They have to be a normal row in `Sales Invoice` to do this
- When saving the `POS Item Option` as a normal row in `Sales Invoice` a reference to the parent item has to be kept. This can be solved by keeping this row directly under the parent row. Multiple `POS Item Option` per parent can be kept like this, each with a Link `renovation_pos_option_for: parent_item_code`
- Some options change qty with the parent, some doesnt.
So we have `change_qty_with_parent` for that which defaults to 1

## Implementation
- Add new Child Table `Renovation POS Option` in `Item` with fieldname `renovation_pos_options`
```
DocType Renovation POS Option
{
    item_code: 'Extra Cheese',
    qty: 2,
    uom: 'Nos', // default values
    rate: 20
    change_qty_with_parent: true
}
```
eg:
```
Example Item; Burger
{
    item_code: 'Burger-BG'
    item_name: 'Burger',
    ...,
    renovation_pos_options: [
        {
            item_code: 'Extra Cheese',
            qty: 2,
            uom: 'Nos',
            rate: 10,
            change_qty_with_parent: true
        },
        {
            item_code: 'Pickles',
            qty: 1,
            uom: 'Nos',
            rate: 15
            change_qty_with_parent: true
        }
    ]
}
```
The above is provided via `renovation_erpnext.renovation_pos.item.getItem` as `pos_options`. The same array will be passed.

### In LTS-Renovation-POS
- `pos_options` is accessible from `item.getItem()` function.
- Interface `InvoiceItem` has `options: POSItemOption[]` field to which the option can be selected and qty added.

### How this is linked to normal Sales Invoice
The `POS Item Option` will be added as a normal row in the `Sales Invoice` generated for the `POS Ticket`. It will have a field `renovation_pos_option_for` having the item_code of the parent item
