## Advanced Queries
`renovation_erpnext.query` function can be invoked using `renovationCore.call()` method.

- pass `debug: true` to get the mysql query shown in the console
- Or filters supports grouping

eg:
```
rcore.call({
    cmd: "renovation_erpnext.query",
    doctype: "Item",
    filters: {
        disabled: 0
    },
    or_filters: {
        item_name: ["LIKE", "%ABC%"],
        description: ["LIKE", "%ABC%"]
    },
    debug: true // gets the mysql query in console
}).then(r => console.log(r));
```