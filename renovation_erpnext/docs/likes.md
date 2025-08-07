# Doc Likes
`frappe.desk.like`

Used to like/unlike any documents by a `User`. The function can be invoked by a logged in user only

```
rcore.call({
    cmd: "frappe.desk.like.toggle_like",
    doctype: "Item",
    name: "Item A",
    add: "Yes" // Yes -> like; (anything else -> unlike)
})
```

All documents will return `_liked_by` property if they are liked by someone